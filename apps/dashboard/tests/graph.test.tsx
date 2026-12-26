import { renderToStaticMarkup } from "react-dom/server";
import { expect, test } from "vitest";
import { fromTop, HEIGHT, lowest, sentenceOf, ticks } from "../src/page/graph.ts";
import { Page } from "../src/page/Page.tsx";
import type { Run, Score } from "../src/shared/run.ts";
import { makeRun } from "./example.ts";

function score(right: number, more: Partial<Score> = {}): Score {
  return { result: "passed", right, counted: 100, expected: { share: 0.8, right: null }, ...more };
}

function show(runs: Run[], problems: { file: string; problem: string }[] = []): string {
  return renderToStaticMarkup(<Page found={{ runs, problems }} engine={null} lost={false} />);
}

test("every dot and every expected line fits in the graph", () => {
  expect(lowest([])).toBe(0.6);
  expect(lowest([makeRun({ score: score(94) })])).toBe(0.6);
  expect(lowest([makeRun({ score: score(55) })])).toBe(0.4);
  expect(lowest([makeRun({ score: score(60) })])).toBe(0.4); // Never on the edge itself.
  expect(lowest([makeRun({ score: score(0) })])).toBe(0);
  expect(ticks(0.4)).toEqual([1, 0.8, 0.6, 0.4]);
  expect([1, 0.7, 0.4].map((share) => Math.round(fromTop(share, 0.4)))).toEqual([
    0,
    HEIGHT / 2,
    HEIGHT,
  ]);
});

test("a run in one sentence says what we expected and what happened", () => {
  const expected = { share: 0.7, right: 14 };
  const failed = score(11, { result: "failed", counted: 20, expected });
  expect(sentenceOf(makeRun({ kind: "exam", exam: 1, reason: null, score: failed }))).toMatch(
    /^Exam 1: ideas with several words, \d\d:\d\d\. Expected at least 14 of 20, got 11 of 20 right \(55%\)\.$/,
  );
  expect(sentenceOf(makeRun())).toContain(
    "Expected at least 80%, got 9 of 10 right (90%). What for: to try it",
  );
  expect(sentenceOf(makeRun({ score: score(9, { result: "not finished" }) }))).toContain(
    "Not enough text to decide.",
  );
});

test("the Engine decides the color, not the page", () => {
  // Enough right answers, but another test of this run failed.
  const page = show([makeRun({ score: score(94, { result: "failed" }) })]);

  expect(page).toContain('<span class="failed"><span class="stem"');
});

test("a run without a result is shown as such", () => {
  expect(show([makeRun({ score: null })])).toContain("no result");
  const running = { request: "a", reason: "why", run: "a-run", step: null, word: null };
  const engine = {
    state: "running" as const,
    running: { ...running, done: null, total: null, right: null },
    answered: [],
  };
  const found = { runs: [makeRun({ id: "a-run", score: null })], problems: [] };
  expect(renderToStaticMarkup(<Page found={found} engine={engine} lost={false} />)).toContain(
    '<span class="no-result">running</span>',
  );
});

test("words from a file are shown as text, never as part of the page", () => {
  const page = show([makeRun({ reason: "<script>alert(1)</script>" })]);

  expect(page).not.toContain("<script>");
});

test("without runs, the page says how to make one", () => {
  expect(show([])).toContain("There are no runs yet");
  expect(show([], [{ file: "runs/x/run.json", problem: "not there" }])).toContain(
    "runs/x/run.json",
  );
});
