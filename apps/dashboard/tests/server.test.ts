import { mkdir, writeFile } from "node:fs/promises";
import { join } from "node:path";
import { beforeAll, expect, test } from "vitest";
import { makeApp } from "../src/server/app.ts";
import { type Formats, readDetails, readFormats, readRuns } from "../src/server/runs.ts";
import { CONTRACTS, example, makeData } from "./example.ts";

let formats: Formats;
beforeAll(async () => {
  formats = await readFormats(CONTRACTS);
});

async function practice(more: object = {}) {
  return {
    "run.json": { ...(await example("practice.run")), ...more },
    "answers.json": await example("practice.answers"),
  };
}

test("shows the numbers of the files, from old to new", async () => {
  const data = await makeData({
    // The folder names say nothing about the order. The dates do.
    "a-new": await practice({ date: "2026-01-03T00:00:00+00:00" }),
    "b-old": {
      "run.json": await example("exam.run"),
      "answers.json": await example("exam.answers"),
    },
  });

  const { runs, problems } = await readRuns(data, formats);

  expect(problems).toEqual([]);
  expect(runs.map((run) => run.id)).toEqual(["b-old", "a-new"]);
  expect(runs[0]).toMatchObject({ kind: "exam", exam: 1, reason: null });
  expect(runs[1]).toMatchObject({ kind: "practice", exam: null, reason: "A made-up example" });
  const { result, right, counted, expected } = await example("practice.answers");
  expect(runs[1]?.score).toEqual({ result, right, counted, expected });
});

test("a run that broke halfway has no score, and is not a problem", async () => {
  const { "run.json": run } = await practice({ result: null });
  const found = await readRuns(await makeData({ broken: { "run.json": run } }), formats);

  expect(found.problems).toEqual([]);
  expect(found.runs[0]?.score).toBeNull();
});

test("one bad file is named, and the other runs still show", async () => {
  const good = await practice();
  const { reason: _, ...old } = good["run.json"];
  const data = await makeData({
    good,
    "not-json": { ...good, "run.json": "{" },
    "wrong-format": { ...good, "answers.json": { ...good["answers.json"], right: "two" } },
    "newer-format": { ...good, "answers.json": { ...good["answers.json"], format: 2 } },
    old: { ...good, "run.json": old },
    "no-answers": { "run.json": good["run.json"] },
    empty: {},
  });

  const { runs, problems } = await readRuns(data, formats);

  expect(runs.map((run) => run.id)).toEqual(["good"]);
  expect(Object.fromEntries(problems.map(({ file, problem }) => [file, problem]))).toEqual({
    "runs/not-json/run.json": "This is not a JSON file.",
    "runs/wrong-format/answers.json": "Wrong format: /right must be integer",
    "runs/newer-format/answers.json": "Wrong format: /format must be equal to constant",
    "runs/old/run.json": expect.stringContaining("parallex history"),
    "runs/no-answers/answers.json": expect.stringContaining("parallex history"),
    "runs/empty/run.json": "The file is not there.",
  });
});

test("without any run it is empty, not broken", async () => {
  expect(await readRuns("/this/is/not/there", formats)).toEqual({ runs: [], problems: [] });
});

test("only this computer's own names are answered", async () => {
  const app = makeApp(await makeData({ one: await practice() }), formats);

  for (const name of ["localhost:4000", "127.0.0.1:4000"]) {
    expect((await app.request(`http://${name}/api/runs`)).status).toBe(200);
  }
  // Another website that points its name at this computer.
  const other = await app.request("http://evil.example:4000/api/runs");
  expect(other.status).toBe(403);
  expect(await other.text()).not.toContain("made-up");
});

test("another website may not read the answer, and the page loads nothing from outside", async () => {
  const app = makeApp(await makeData({}), formats);
  const { headers } = await app.request("http://localhost/api/runs", {
    headers: { Origin: "http://evil.example" },
  });

  expect(headers.get("Access-Control-Allow-Origin")).toBeNull();
  expect(headers.get("Content-Security-Policy")).toBe("default-src 'self'");
});

test("the server gives the page, and never a file of the runs", async () => {
  const data = await makeData({ one: await practice() });
  const page = join(data, "page");
  await mkdir(page);
  await writeFile(join(page, "index.html"), "the page");
  const app = makeApp(data, formats, page);

  expect(await (await app.request("http://localhost/")).text()).toBe("the page");
  for (const path of ["/runs/one/run.json", "/../runs/one/run.json", "/%2e%2e/runs/one/run.json"]) {
    expect((await app.request(`http://localhost${path}`)).status).toBe(404);
  }
  expect((await app.request("http://localhost/api/runs", { method: "POST" })).status).toBe(404);
});

test("one run comes with every answer, exactly as the Engine saved it", async () => {
  const app = makeApp(await makeData({ one: await practice() }), formats);
  const response = await app.request("http://localhost/api/runs/one");
  const found = await response.json();
  const saved = await example("practice.answers");

  expect(response.status).toBe(200);
  expect(found.answers).toEqual(saved.answers);
  expect(found.tests).toEqual(saved.tests);
  expect(found).toMatchObject({
    addedLater: false,
    seconds: 1.5,
    attributes: { words_in_the_texts: { en: 1000, fa: 1200 } },
    code: "aaaaaaaaaaaa",
    wordLists: "bbbbbbbbbbbb",
  });
});

test("the graph gets no answers, so the list stays small", async () => {
  const { runs } = await readRuns(await makeData({ one: await practice() }), formats);

  expect(Object.keys(runs[0] ?? {})).toEqual([
    "id",
    "kind",
    "exam",
    "date",
    "reason",
    "score",
    "step",
    "stopped",
    "tooLittle",
    "repeats",
    "attributes",
    "code",
    "wordLists",
  ]);
});

test("only the name of a run is accepted, never a path to another file", async () => {
  const data = await makeData({ one: await practice() });
  await mkdir(join(data, "secret"));
  await writeFile(join(data, "secret", "run.json"), JSON.stringify(await example("practice.run")));
  const app = makeApp(data, formats);

  for (const id of ["two", "../secret", "%2e%2e%2fsecret", "one%2f..%2f..%2fsecret", "..", "."]) {
    expect(await readDetails(data, decodeURIComponent(id), formats)).toBeNull();
    expect((await app.request(`http://localhost/api/runs/${id}`)).status).not.toBe(422);
    expect(await (await app.request(`http://localhost/api/runs/${id}`)).text()).not.toContain(
      '"answers"',
    );
  }
});

test("a run with a bad file says which one", async () => {
  const good = await practice();
  const app = makeApp(await makeData({ bad: { ...good, "answers.json": "{" } }), formats);
  const response = await app.request("http://localhost/api/runs/bad");

  expect(response.status).toBe(422);
  expect(await response.json()).toEqual({
    file: "runs/bad/answers.json",
    problem: "This is not a JSON file.",
  });
});
