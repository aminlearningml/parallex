import { renderToStaticMarkup } from "react-dom/server";
import { expect, test } from "vitest";
import { beforeOf } from "../src/page/different.ts";
import { Since, WordList } from "../src/page/Since.tsx";
import { makeApp } from "../src/server/app.ts";
import { changedWords } from "../src/server/changed.ts";
import { readFormats } from "../src/server/runs.ts";
import type { Attributes, Mark, Run } from "../src/shared/run.ts";
import { CONTRACTS, example, makeAnswer, makeData, makeDetails, makeRun } from "./example.ts";

function run(id: string, attributes: Partial<Attributes> = {}, more: Partial<Run> = {}): Run {
  return makeRun({ id, attributes: { ...makeRun().attributes, ...attributes }, ...more });
}

const show = (now: Run, before?: Run) =>
  renderToStaticMarkup(<Since run={now} before={before} />).replaceAll("&#x27;", "'");

test("a run is compared with the last one of its kind that has a result", () => {
  const runs = [
    run("practice 1"),
    run("exam 1", {}, { kind: "exam", exam: 1 }),
    run("stopped", {}, { score: null, stopped: true }),
    run("practice 2"),
    run("exam 2", {}, { kind: "exam", exam: 2 }),
    run("real", {}, { kind: "real" }),
  ];

  expect(runs.map((each) => beforeOf(runs, each)?.id)).toEqual([
    undefined,
    undefined,
    "practice 1",
    "practice 1",
    "exam 1",
    undefined,
  ]);
});

test("it names the settings and both results, and never what did it", () => {
  const old = run("a", { word_forms: "not counted" });

  expect(show(run("b"), old)).toContain("<strong>Word forms:</strong> from not counted to counted");
  expect(show(run("b"), old)).toContain("Before: 9 of 10 right. After: <strong>9 of 10 right");
  expect(show(run("b"), old)).not.toContain("which one did it");
  expect(show(run("b", {}, { code: "x", wordLists: "x" }), old)).toContain(
    "Also changed: the code and the word lists. We can't tell which one did it.",
  );
  expect(show(run("b", {}, { code: "x" }), run("a"))).toContain("Only smaller things: the code.");
  expect(show(run("b"), run("a"))).toContain("Nothing that the Engine saves.");
});

test("a practice run doesn't name a setting that it can't show, an exam does", () => {
  const other = { several_words: "another way" };
  const exam = (n: number) => ({ kind: "exam" as const, exam: n });

  expect(show(run("b", other), run("a"))).not.toContain("several words");
  expect(show(run("b", other, exam(2)), run("a", {}, exam(1)))).toContain(
    "How ideas with several words are compared",
  );
  expect(show(run("b", {}, exam(2)), run("a", {}, exam(1)))).toContain(
    "Other words, so we can't compare them one by one.",
  );
});

test("the first run says that there is nothing to compare", () => {
  expect(show(run("a"))).toContain(
    "This is the first practice run, so there is nothing to compare.",
  );
  expect(show(run("a", {}, { kind: "real" }))).toContain("This is the first exam of its kind,");
});

test("an empty list of words is left out", () => {
  const none = { nowRight: [], nowWrong: [], nowTooLittle: [] };
  const list = renderToStaticMarkup(
    <WordList words={{ ...none, nowRight: ["a", "b"], nowTooLittle: ["c"] }} />,
  );

  expect(list).toContain("<strong>Now right</strong><bdi>a, b</bdi>");
  expect(list).toContain("Now too little text");
  expect(list).not.toContain("Now wrong");
  expect(renderToStaticMarkup(<WordList words={none} />)).toContain("No word went from right");
});

test("a word counts as changed when both runs tested it and the mark is another one", () => {
  const word = (asked: string, mark: Mark, counts = true) => makeAnswer({ asked, mark, counts });
  const before = makeDetails({
    answers: [
      word("up", "wrong"),
      word("down", "right"),
      word("same", "wrong"),
      word("less", "right"),
      word("extra", "right"),
      word("gone", "right"),
    ],
  });
  const after = makeDetails({
    answers: [
      word("up", "right"),
      word("down", "wrong"),
      word("same", "wrong"),
      word("less", "not enough text", false),
      word("extra", "wrong", false),
      word("new", "wrong"),
    ],
  });

  expect(changedWords(before, after)).toEqual({
    nowRight: ["up"],
    nowWrong: ["down"],
    nowTooLittle: ["less"],
  });
});

test("the server compares two runs, and only runs that are there", async () => {
  const files = {
    "run.json": await example("practice.run"),
    "answers.json": await example("practice.answers"),
  };
  const data = await makeData({ one: files, two: files, bad: { "run.json": "{" } });
  const app = makeApp(data, await readFormats(CONTRACTS));
  const ask = (path: string) => app.request(`http://localhost/api/runs/${path}`);

  expect(await (await ask("two/since/one")).json()).toEqual({
    nowRight: [],
    nowWrong: [],
    nowTooLittle: [],
  });
  expect((await ask("two/since/..%2Fone")).status).toBe(404);
  expect((await ask("two/since/bad")).status).toBe(422);
});
