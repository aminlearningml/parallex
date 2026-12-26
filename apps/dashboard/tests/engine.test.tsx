// Asking the Engine for something: what the server lets through, and what the page shows.

import { mkdir, readdir, readFile, writeFile } from "node:fs/promises";
import { join } from "node:path";
import { renderToStaticMarkup } from "react-dom/server";
import { beforeAll, expect, test } from "vitest";
import { EngineNow } from "../src/page/Engine.tsx";
import { makeApp } from "../src/server/app.ts";
import { readEngine } from "../src/server/engine.ts";
import { type Formats, readDetails, readFormats } from "../src/server/runs.ts";
import type { Answered, Engine } from "../src/shared/engine.ts";
import { CONTRACTS, example, makeData } from "./example.ts";

let formats: Formats;
beforeAll(async () => {
  formats = await readFormats(CONTRACTS);
});

/** A data folder where the Engine gave this sign of life. */
async function engineIs(state: Engine["state"], seen = new Date()): Promise<string> {
  const data = await makeData({});
  await mkdir(join(data, "requests"));
  if (state !== "missing") {
    const found = { ...(await example("progress")), state, seen: seen.toISOString() };
    if (state !== "running") found.running = null;
    await writeFile(join(data, "progress.json"), JSON.stringify(found));
  }
  return data;
}

const OURS = "http://localhost:4000";
const RUN = { kind: "practice", reason: "to try" };
const STOP = { kind: "stop", request: "a-request" };
const MARK = { kind: "mark", run: "a-run", answer: 0, odd: true };

function send(data: string, wish: unknown, headers: Record<string, string> = { Origin: OURS }) {
  return makeApp(data, formats).request(`${OURS}/api/requests`, {
    method: "POST",
    headers,
    body: typeof wish === "string" ? wish : JSON.stringify(wish),
  });
}

const requests = (data: string) => readdir(join(data, "requests"));

test("the examples of a request follow the format", async () => {
  for (const kind of ["practice", "mark", "on", "stop"])
    expect(formats.request(await example(`${kind}.request`))).toBe(true);
});

test("a wish becomes one file that the Engine knows", async () => {
  for (const wish of [RUN, MARK, STOP, { kind: "off" }]) {
    const data = await engineIs("waiting");
    const answer = await send(data, wish);
    const { request } = await answer.json();
    const saved = JSON.parse(await readFile(join(data, "requests", `${request}.json`), "utf-8"));

    expect(answer.status).toBe(202);
    expect(await requests(data)).toEqual([`${request}.json`]);
    expect(formats.request(saved)).toBe(true);
    expect(saved).toMatchObject({ ...wish, format: 1 });
    expect(Math.abs(Date.now() - Date.parse(saved.asked))).toBeLessThan(5000);
  }
});

test("another website can't ask for anything", async () => {
  const data = await engineIs("waiting");
  const others: Record<string, string>[] = [
    {},
    { Origin: "https://example.com" },
    { Origin: "null" },
    { Origin: "http://localhost:5000" },
  ];

  for (const headers of others) expect((await send(data, RUN, headers)).status).toBe(403);
  expect(await requests(data)).toEqual([]);
});

test("an exam, or anything unknown, never becomes a request", async () => {
  const data = await engineIs("waiting");
  const wishes = [
    { ...RUN, kind: "exam" },
    { ...RUN, kind: "real" },
    { ...RUN, real: true },
    { ...RUN, reason: " " },
    { ...RUN, reason: "a".repeat(301) },
    { kind: "practice" },
    { ...MARK, answer: -1 },
    { ...MARK, reason: "both" },
    { kind: "stop" },
    { kind: "off", reason: "tired" },
    null,
    "{",
    [RUN],
  ];

  for (const wish of wishes) expect((await send(data, wish)).status).toBe(400);
  expect((await send(data, { ...RUN, reason: "a".repeat(20_000) })).status).toBe(413);
  expect(await requests(data)).toEqual([]);
});

test("the Engine can be turned on when it is off, and a run can only be stopped", async () => {
  const status = async (data: string, wish: unknown) => (await send(data, wish)).status;
  const missing = await engineIs("missing");
  const off = await engineIs("off");
  const busy = await engineIs("running");

  expect(await status(missing, { kind: "on" })).toBe(409);
  expect(await status(off, { kind: "on" })).toBe(202);
  expect(await status(off, STOP)).toBe(409);
  expect(await status(busy, STOP)).toBe(202);
  expect(await status(busy, { kind: "off" })).toBe(409);
});

test("nothing is asked when the Engine is off, and no second run during a run", async () => {
  const off = await engineIs("off");
  const busy = await engineIs("running");

  expect((await send(off, RUN)).status).toBe(409);
  expect((await send(off, MARK)).status).toBe(409);
  expect((await send(busy, RUN)).status).toBe(409);
  expect((await send(busy, MARK)).status).toBe(202); // A mark can wait.
  expect(await requests(off)).toEqual([]);
});

test("without a sign of life for 10 seconds, there is no Engine", async () => {
  const now = Date.now();
  const seen = async (ago: number) =>
    (await readEngine(await engineIs("waiting", new Date(now - ago)), formats, now)).state;

  expect(await seen(9000)).toBe("waiting");
  expect(await seen(11_000)).toBe("missing");
  const broken = await engineIs("waiting");
  await writeFile(join(broken, "progress.json"), "{");
  expect((await readEngine(broken, formats)).state).toBe("missing");
});

test("the marks of a run come with its answers", async () => {
  const files = {
    "run.json": await example("practice.run"),
    "answers.json": await example("practice.answers"),
  };
  const data = await makeData({
    marked: { ...files, "marks.json": await example("marks") },
    plain: files,
    bad: { ...files, "marks.json": "{" },
  });

  expect(await readDetails(data, "marked", formats)).toMatchObject({ odd: [0] });
  expect(await readDetails(data, "plain", formats)).toMatchObject({ odd: [] });
  expect(await readDetails(data, "bad", formats)).toMatchObject({ file: "runs/bad/marks.json" });
});

function show(engine: Partial<Engine>, sent: string | null = null, at = Date.now()): string {
  const all: Engine = { state: "waiting", running: null, answered: [], ...engine };
  return renderToStaticMarkup(
    <EngineNow
      engine={all}
      sent={sent === null ? null : { request: sent, at }}
      start={() => {}}
      open={() => {}}
    />,
  );
}

const LOCKED = /<button[^>]*disabled[^>]*>New run/;

test("the button works only when the Engine is ready", () => {
  expect(show({ state: "missing" })).toContain("up --build");
  expect(show({ state: "missing" })).not.toContain("<button");
  expect(show({ state: "off" })).toMatch(LOCKED);
  expect(show({})).not.toMatch(LOCKED);
  // Just asked: one press starts one run. But it never stays locked without an answer.
  expect(show({}, "mine")).toMatch(LOCKED);
  expect(show({}, "mine", Date.now() - 11_000)).not.toMatch(LOCKED);
});

test("there is one button to turn it on, to turn it off, or to stop the run", async () => {
  const { running } = await example("progress");

  expect(show({ state: "off" })).toContain(">Turn on</button>");
  expect(show({})).toContain(">Turn off</button>");
  const busy = show({ state: "running", running });
  expect(busy).toContain(">Stop this run</button>");
  expect(busy).not.toContain("New run");
});

test("while it runs, the page shows the step, the word and how many are right", async () => {
  const { running } = await example("progress");
  const page = show({ state: "running", running });

  expect(page).toContain("What for? A made-up reason.");
  expect(page).toContain("3 of 10: <bdi>example</bdi>. 2 right so far");
  expect(page).toMatch(/class="over".*reading the counts.*class="here".*comparing the words/);
});

test("it says how my own request ended, and is silent about others", () => {
  const answered = (status: Answered["status"], more = {}) => [
    { request: "mine", status, why: null, run: "a-run", step: null, ...more },
  ];

  expect(show({ answered: answered("done") }, "mine")).toContain("Your run is done.");
  expect(show({ answered: answered("done") }, "other")).not.toContain("Your run");
  expect(
    show({ answered: answered("broke", { step: "the other tests", why: "Full disk." }) }, "mine"),
  ).toContain("Your run broke at: the other tests. Full disk.");
  expect(show({ answered: answered("stopped") }, "mine")).toContain("You stopped the run");
  expect(show({ answered: answered("refused", { why: "Too old.", run: null }) }, "mine")).toContain(
    "It refused your request. Too old.",
  );
});
