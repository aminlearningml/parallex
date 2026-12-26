import { renderToStaticMarkup } from "react-dom/server";
import { expect, test } from "vitest";
import { type Group, groupsOf } from "../src/page/groups.ts";
import { Page } from "../src/page/Page.tsx";
import { SameAnswers } from "../src/page/Popup.tsx";
import { readFormats, readRuns } from "../src/server/runs.ts";
import type { Run } from "../src/shared/run.ts";
import { CONTRACTS, example, makeData, makeRun } from "./example.ts";

const ids = (runs: Run[]) => groupsOf(runs).map((group) => group.map(({ id }) => id).join(" "));

test("runs that repeat the one before share a dot", () => {
  expect(
    ids([
      makeRun({ id: "a" }),
      makeRun({ id: "b", repeats: true }),
      makeRun({ id: "c", repeats: true }),
      makeRun({ id: "d" }),
      makeRun({ id: "e", repeats: true }),
    ]),
  ).toEqual(["a b c", "d e"]);
});

test("a run with another setting or another result keeps its own dot", () => {
  const { attributes, score } = makeRun();
  const other = { ...attributes, several_words: "another way" };

  expect(
    ids([makeRun({ id: "a" }), makeRun({ id: "b", repeats: true, attributes: other })]),
  ).toEqual(["a", "b"]);
  expect(
    ids([
      makeRun({ id: "a" }),
      makeRun({ id: "b", repeats: true, score: score && { ...score, result: "failed" } }),
    ]),
  ).toEqual(["a", "b"]);
});

test("the server compares every answer with the run right before", async () => {
  const run = await example("practice.run");
  const answers = await example("practice.answers");
  const on = (day: number, more: object = {}) => ({
    "run.json": { ...run, date: `2026-01-0${day}T00:00:00+00:00`, ...more },
    "answers.json": answers,
  });
  const [first, ...rest] = answers.answers;
  const moved = { ...answers, answers: [{ ...first, place: first.place + 1 }, ...rest] };
  const data = await makeData({
    one: on(1),
    same: on(2),
    moved: { ...on(3), "answers.json": moved },
    broken: { "run.json": on(4, { result: null })["run.json"] },
    after: on(5),
  });

  const { runs } = await readRuns(data, await readFormats(CONTRACTS));

  expect(runs.map(({ id, repeats }) => [id, repeats])).toEqual([
    ["one", false],
    ["same", true],
    ["moved", false],
    ["broken", false],
    ["after", false],
  ]);
});

test("one dot says how often, and why the first run was made", () => {
  const runs = [makeRun({ reason: "the first why" }), makeRun({ id: "b", repeats: true })];
  const page = renderToStaticMarkup(
    <Page found={{ runs, problems: [] }} engine={null} lost={false} />,
  );

  expect(page.match(/class="run"/g)).toHaveLength(1);
  expect(page).toContain("<strong>twice</strong>");
  expect(page).toContain('<span class="why">the first why</span>');
  expect(page).toContain("9 of 10");
});

test("the pop-up lists every run behind the dot, each with its own reason", () => {
  const group: Group = [
    makeRun({ id: "a", reason: "one why" }),
    makeRun({ id: "b", reason: "another why" }),
  ];
  const list = renderToStaticMarkup(<SameAnswers group={group} id="b" open={() => {}} />);

  expect(list).toContain("one why");
  expect(list).toMatch(/aria-pressed="true"[^>]*><strong>[\d:]+<\/strong> another why/);
});
