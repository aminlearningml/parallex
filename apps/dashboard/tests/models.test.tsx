// The AI models: does the page show exactly what the Engine decided?

import { writeFile } from "node:fs/promises";
import { join } from "node:path";
import { renderToStaticMarkup } from "react-dom/server";
import { beforeAll, expect, test } from "vitest";
import { AboutModel, marked } from "../src/page/ModelPopup.tsx";
import { Going, Overview } from "../src/page/Models.tsx";
import { makeApp } from "../src/server/app.ts";
import type { ReadersFile } from "../src/server/readers.ts";
import { type Formats, readFormats } from "../src/server/runs.ts";
import type { ModelTest } from "../src/shared/reader.ts";
import { CONTRACTS, example, makeData } from "./example.ts";

let formats: Formats;
let file: ReadersFile;
let finished: ReadersFile["tests"][number];
let going: ReadersFile["tests"][number];
beforeAll(async () => {
  formats = await readFormats(CONTRACTS);
  file = (await example("readers")) as unknown as ReadersFile;
  [finished, going] = file.tests as [typeof finished, typeof going];
});

async function ask(content: string | null, path = ""): Promise<Response> {
  const data = await makeData({});
  if (content !== null) await writeFile(join(data, "readers.json"), content);
  return makeApp(data, formats).request(`http://localhost/api/models${path}`);
}

test("the list has no answers, and one test has them all", async () => {
  const list = await (await ask(JSON.stringify(file))).json();
  const one = await (await ask(JSON.stringify(file), `/${finished.id}`)).json();

  expect(list.tests).toHaveLength(2);
  expect(JSON.stringify(list)).not.toContain("answers");
  expect(one.answers).toEqual(finished.answers);
  expect(one.needed).toEqual(file.needed);
  expect((await ask(JSON.stringify(file), "/other")).status).toBe(404);
});

test("no file is fine, and a broken one says so", async () => {
  expect(await (await ask(null)).json()).toEqual({ needed: null, tests: [], problem: null });
  expect((await (await ask("{")).json()).problem).toContain("readers.json");
});

const show = (tests: ModelTest[]) =>
  renderToStaticMarkup(
    <Overview found={{ needed: file.needed, tests, problem: null }} open={() => {}} />,
  );

test("the color comes from the Engine, not from the number", () => {
  const strange = { ...finished, right: { count: 1, of: 100, share: 0.01, enough: true } };

  expect(show([finished])).not.toContain("bar-of right");
  expect(show([strange])).toContain("bar-of right");
  expect(show([going])).toContain("bar-of unfinished");
});

test("other sentences get their own graph", () => {
  expect(show([finished, going]).match(/<h2>[^<]*practice sentences/g)).toHaveLength(2);
  expect(show([])).toContain("no tests of AI models yet");
});

test("a test that is going shows how far it is, and says when it is quiet", () => {
  const at = Date.parse(going.updated);
  const after = (seconds: number) =>
    renderToStaticMarkup(<Going test={{ ...going, seconds: 20 }} now={at + seconds * 1000} />);

  expect(after(10)).toContain("is reading");
  expect(after(10)).toContain("1 of 10 sentences. About 3 minutes left.");
  expect(after(200)).toContain("No new answer since");
});

test("the pop-up never says that a model passed", () => {
  const about = (result: ModelTest["result"]) =>
    renderToStaticMarkup(<AboutModel test={{ ...finished, needed: file.needed, result }} />);

  expect(about("reached")).toContain("no pass yet");
  expect(about("not reached")).toContain("not good enough yet");
  expect(about("not reached")).toContain("1 of 2 (50%)");
  expect(about("not reached")).toContain("1 without an answer");
});

test("only the two words themselves are marked, and the sentence stays whole", () => {
  const answer = { ...finished.answers[0], text: "او «صبر» کرد، صبرش زیاد بود.", noun: "صبر" };
  const pieces = marked(answer as (typeof finished.answers)[number]);

  expect(pieces.map((piece) => piece.text).join("")).toBe(answer.text);
  expect(pieces.filter((piece) => piece.asked).map((piece) => piece.text)).toEqual([
    "«صبر»",
    "کرد،",
  ]);
});
