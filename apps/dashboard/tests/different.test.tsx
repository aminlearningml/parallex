import { renderToStaticMarkup } from "react-dom/server";
import { expect, test } from "vitest";
import { Different } from "../src/page/Different.tsx";
import {
  ATTRIBUTES,
  type Attribute,
  alsoInWords,
  changesOf,
  partsOf,
} from "../src/page/different.ts";
import type { Attributes, Run } from "../src/shared/run.ts";
import { makeRun } from "./example.ts";

const [forms, origin, amount, several] = ATTRIBUTES as [Attribute, Attribute, Attribute, Attribute];

function run(id: string, attributes: Partial<Attributes> = {}, more: Partial<Run> = {}): Run {
  return makeRun({ id, attributes: { ...makeRun().attributes, ...attributes }, ...more });
}

const labels = (runs: Run[], attribute: Attribute) =>
  partsOf(runs, attribute).map(({ count, label }) => [count, label]);

const text = (en: number | null, fa: number | null) => ({ words_in_the_texts: { en, fa } });

test("a row has one part for each value, as wide as its runs", () => {
  const no = { word_forms: "not counted" } as const;

  expect(labels([run("a", no), run("b"), run("c"), run("d", no)], forms)).toEqual([
    [1, "not counted"],
    [2, "counted"],
    [1, "not counted"],
  ]);
  expect(partsOf([], forms)).toEqual([]);
});

test("the values are in plain words, also when they were not saved", () => {
  const mixed = { origin: { en: "unchecked", fa: "native" } };

  expect(
    labels([run("a", mixed), run("b"), run("c", { origin: { en: null, fa: null } })], origin),
  ).toEqual([
    [1, "English: all texts, Persian: only texts that look native"],
    [1, "only texts that look native"],
    [1, "not saved"],
  ]);
  expect(labels([run("a", text(null, 5)), run("b", { several_words: null })], amount)).toEqual([
    [1, "not saved"],
    [1, "about 2,000"],
  ]);
});

test("a little more or less text is not called different", () => {
  const runs = [
    run("a", text(111e6, 111e6)),
    run("b", text(107e6, 113e6)),
    run("c", text(214e6, 241e6)),
  ];

  expect(labels(runs, amount)).toEqual([
    [2, "about 220 million"],
    [1, "about 460 million"],
  ]);
});

test("before and after are the runs closest to the change that can show it", () => {
  const old = { word_forms: "not counted" } as const;
  const runs = [
    run("a", old),
    run("b", old),
    run("broken", old, { score: null }),
    run("exam", {}, { kind: "real" }),
    run("c"),
    run("d"),
  ];
  const { compared, without } = changesOf(runs, forms);
  const [change, ...others] = compared;

  expect([others, without]).toEqual([[], 0]);
  expect([change?.at.id, change?.before?.id, change?.after?.id]).toEqual(["exam", "b", "c"]);
});

test("it names everything else that changed, and never what did it", () => {
  const runs = [
    run("a", { several_words: "one" }, { kind: "exam", exam: 1 }),
    run(
      "b",
      { several_words: "two", ...text(9000, 9000) },
      { kind: "exam", exam: 2, code: "new", wordLists: "new" },
    ),
  ];

  expect(changesOf(runs, several).compared[0]?.also).toEqual([
    "amount of text",
    "the words of the exam",
    "the code",
    "the word lists",
  ]);
  expect(alsoInWords(["the code"])).toBe(
    "Also different: the code. So we can't tell which one did it.",
  );
  expect(alsoInWords(["amount of text", "the code"])).toContain("amount of text and the code.");
  expect(
    changesOf([run("a", { word_forms: "not counted" }), run("b")], forms).compared[0]?.also,
  ).toEqual([]);
});

test("without a result on both sides, it says so", () => {
  const runs = [run("a", { several_words: "one" }), run("b", {}, { kind: "exam", exam: 1 })];
  const page = (attribute: Attribute) =>
    renderToStaticMarkup(<Different runs={runs} chosen={attribute} open={() => {}} />);

  expect(page(several)).toContain("there is no result both before and after");
  expect(page(forms)).toContain("It was the same in every run.");
});

test("when a value goes back and forth, the same two results are shown once", () => {
  const one = { several_words: "one" };
  const two = { several_words: "two" };
  const runs = [
    run("exam 1", one, { kind: "exam", exam: 1 }),
    run("cloud", two),
    run("mac", one),
    run("cloud again", two),
    run("exam 2", two, { kind: "exam", exam: 2 }),
  ];
  const { compared, without } = changesOf(runs, several);

  expect(compared.map(({ at, before, after }) => [at.id, before.id, after.id])).toEqual([
    ["cloud again", "exam 1", "exam 2"],
  ]);
  expect(without).toBe(1); // From two to one: no exam had "two" before it.
});
