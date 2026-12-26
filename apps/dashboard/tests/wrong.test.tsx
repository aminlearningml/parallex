import { renderToStaticMarkup } from "react-dom/server";
import { expect, test } from "vitest";
import type { Marking } from "../src/page/Answer.tsx";
import { oftenOf, WrongList } from "../src/page/Wrong.tsx";
import { makeApp } from "../src/server/app.ts";
import { readFormats } from "../src/server/runs.ts";
import { wrongNow } from "../src/server/wrong.ts";
import type { Details, Mark } from "../src/shared/run.ts";
import type { Wrong } from "../src/shared/wrong.ts";
import { CONTRACTS, example, makeAnswer, makeData, makeDetails } from "./example.ts";

/** A practice run on this day of January, with these marks. */
function practice(day: number, marks: Record<string, Mark>, more: Partial<Details> = {}): Details {
  return makeDetails({
    id: `day-${day}`,
    date: `2026-01-0${day}T00:00:00+00:00`,
    answers: Object.entries(marks).map(([asked, mark]) =>
      makeAnswer({
        asked,
        mark,
        place: mark === "right" ? 1 : 9,
        counts: mark !== "not enough text",
      }),
    ),
    ...more,
  });
}

const marking: Marking = { odd: [], sent: [], problem: null, off: false, mark: () => {} };

function show(found: Wrong | null): string {
  if (!found) throw new Error("There should be a run.");
  return renderToStaticMarkup(<WrongList found={found} marking={marking} />);
}

test("only the words that are wrong in the newest run, the most stubborn first", () => {
  const found = wrongNow([
    practice(3, { fixed: "right", late: "wrong", always: "wrong" }),
    practice(1, { fixed: "wrong", late: "right", always: "wrong" }),
    practice(2, { fixed: "wrong", late: "not enough text", always: "wrong" }),
  ]);

  expect(found?.run.id).toBe("day-3");
  expect(
    found?.words.map(({ answer, at, history, times }) => [answer.asked, at, history, times]),
  ).toEqual([
    ["always", 2, ["wrong", "wrong", "wrong"], 3],
    ["late", 1, ["right", "not enough text", "wrong"], 1],
  ]);
});

test("runs in a row with the same answers share a square, but each one counts", () => {
  const found = wrongNow([
    practice(1, { a: "wrong" }),
    practice(
      2,
      { a: "wrong" },
      { answers: [makeAnswer({ asked: "a", mark: "wrong", place: 9, first: null })] },
    ),
    practice(3, { a: "wrong", b: "right" }),
  ]);

  expect(found?.stretches.map(({ runs }) => runs)).toEqual([2, 1]);
  expect(found?.words[0]).toMatchObject({ history: ["wrong", "wrong"], times: 3 });
  expect(found?.runs).toBe(3);
});

test("the same answer at another place is not the same", () => {
  const moved = [makeAnswer({ asked: "a", mark: "wrong", place: 7 })];
  const found = wrongNow([practice(1, { a: "wrong" }), practice(2, {}, { answers: moved })]);

  expect(found?.stretches).toHaveLength(2);
});

test("exams and runs without a result are left out", () => {
  const found = wrongNow([
    practice(1, { a: "wrong" }),
    practice(2, { b: "wrong" }, { kind: "exam" }),
    practice(3, {}, { score: null }),
  ]);

  expect(found?.run.id).toBe("day-1");
  expect(found?.runs).toBe(1);
  expect(wrongNow([practice(1, {}, { score: null })])).toBeNull();
});

test("a word that doesn't count in the score is not in the list", () => {
  const extra = [makeAnswer({ mark: "wrong", counts: false })];

  expect(wrongNow([practice(1, {}, { answers: extra })])?.words).toEqual([]);
});

test("a word that is new says so for the older runs", () => {
  const found = wrongNow([practice(1, { a: "right" }), practice(2, { a: "right", b: "wrong" })]);

  expect(found?.words[0]?.history).toEqual([null, "wrong"]);
  expect(show(found)).toContain("not tested");
});

test("the page says how many are wrong, and how often", () => {
  const one = wrongNow([practice(1, { a: "wrong" })]);
  const two = wrongNow([practice(1, { a: "wrong", b: "wrong" })]);

  expect(show(one)).toContain("The word that is wrong now");
  expect(show(two)).toContain("The 2 words that are wrong now");
  expect(show(wrongNow([practice(1, { a: "right" })]))).toContain("No word is wrong now");
  expect([oftenOf(1, 1), oftenOf(3, 3), oftenOf(1, 3)]).toEqual([
    "wrong in the only run",
    "wrong in all 3 runs",
    "wrong in 1 of 3 runs",
  ]);
});

test("the server gives the list, and null without any run", async () => {
  const formats = await readFormats(CONTRACTS);
  const files = {
    "run.json": await example("practice.run"),
    "answers.json": await example("practice.answers"),
  };
  const ask = async (data: string) =>
    (await makeApp(data, formats).request("http://localhost/api/wrong")).json();
  const wrong = files["answers.json"].answers.filter(
    (answer: { mark: Mark; counts: boolean }) => answer.mark === "wrong" && answer.counts,
  );

  expect((await ask(await makeData({ one: files }))).words).toHaveLength(wrong.length);
  expect(await ask(await makeData({}))).toBeNull();
});
