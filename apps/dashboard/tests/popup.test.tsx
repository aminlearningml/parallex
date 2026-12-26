import { renderToStaticMarkup } from "react-dom/server";
import { expect, test } from "vitest";
import type { Marking } from "../src/page/Answer.tsx";
import { settle } from "../src/page/ask.ts";
import { About } from "../src/page/Popup.tsx";
import {
  howWasItTested,
  inWords,
  whatFor,
  whatHappened,
  whatWasTested,
  whatWeExpected,
} from "../src/page/questions.ts";
import { AT_ONCE, chipsOf, columnsOf, samplesAt, shuffle } from "../src/page/samples.ts";
import { makeAnswer, makeDetails } from "./example.ts";

function marking(more: Partial<Marking> = {}): Marking {
  return { odd: [], sent: [], problem: null, off: false, mark: () => {}, ...more };
}

const exam = makeDetails({
  kind: "exam",
  exam: 1,
  score: { result: "failed", right: 11, counted: 20, expected: { share: 0.7, right: 14 } },
  answers: [
    makeAnswer({ part: "several words", choices: 247, needed_place: 12 }),
    makeAnswer({ part: "several words", choices: 191, needed_place: 9 }),
  ],
});

test("the six answers use the numbers of the run", () => {
  expect(whatFor(exam)).toBe("to try it");
  expect(whatWasTested(exam)).toMatch(/^20 words of ideas/);
  expect(howWasItTested(exam)).toContain("top 12 of 247, or top 9 of 191");
  expect(whatWeExpected(exam)).toBe("14 of 20 right");
  expect(whatHappened(exam)).toBe("11 of 20 right (55%)");
});

test("a reason that is missing or added later is shown as such", () => {
  expect(whatFor(makeDetails({ reason: null }))).toBe("Nobody wrote it down.");
  expect(whatFor(makeDetails({ addedLater: true }))).toContain("Added later");
});

test("it says what the numbers don't show", () => {
  const run = makeDetails({
    tests: [
      { name: "one", result: "passed" },
      { name: "two", result: "can't tell" },
    ],
    tooLittle: 1,
  });

  expect(inWords(run)).toBe(
    "The run passed. 1 more had too little text, so they don't count. 1 of its 2 tests passed.",
  );
  // And it names the one that did not pass.
  expect(renderToStaticMarkup(<About run={run} marking={marking()} />)).toContain(
    "two: <strong>can&#x27;t tell",
  );
});

test("every order of the samples is about as likely", () => {
  const seen: Record<string, number> = {};
  let seed = 1;
  // Random, but the same in every test.
  const random = () => {
    seed = (seed * 16807) % 2147483647;
    return seed / 2147483647;
  };
  for (let n = 0; n < 6000; n++) {
    const order = shuffle(["a", "b", "c"], random).join("");
    seen[order] = (seen[order] ?? 0) + 1;
  }

  expect(Object.keys(seen)).toHaveLength(6);
  for (const times of Object.values(seen)) expect(Math.abs(times - 1000)).toBeLessThan(150);
});

test("'Show others' shows every answer once before it repeats", () => {
  const mixed = Array.from({ length: 12 }, (_, n) => makeAnswer({ asked: `${n}` }));
  const shown = [0, 1, 2].flatMap((turn) => samplesAt(mixed, turn, false));

  expect(shown).toEqual(mixed);
  expect(samplesAt(mixed, 3, false)).toEqual(mixed.slice(0, AT_ONCE));
});

test("'only wrong ones' shows only wrong ones, and nothing when there are none", () => {
  const wrong = makeAnswer({ asked: "wrong", mark: "wrong" });
  const unclear = makeAnswer({ mark: "not enough text", counts: false });

  expect(samplesAt([makeAnswer(), wrong, unclear], 0, true)).toEqual([wrong]);
  expect(samplesAt([makeAnswer()], 3, true)).toEqual([]);
});

test("the correct word stands at its own place, also when it is far down", () => {
  const words = (more: object) =>
    chipsOf(makeAnswer(more)).map(({ place, word, correct }) => [place, word, correct]);

  expect(words({})).toEqual([
    [1, "other", false],
    [2, "good", true],
    [3, "third", false],
  ]);
  expect(words({ place: 40, first: ["other"] })).toEqual([
    [1, "other", false],
    [40, "good", true],
  ]);
  expect(words({ first: null })).toEqual([[2, "good", true]]);
});

test("a run that broke still says what it was for", () => {
  const page = renderToStaticMarkup(
    <About
      run={makeDetails({ score: null, answers: [], tests: [], step: "the other tests" })}
      marking={marking()}
    />,
  );

  expect(page).toContain("to try it");
  expect(page).toContain("There is no result");
  expect(page).toContain("The last step it reached: the other tests.");
});

test("words from the web are shown as text, never as part of the page", () => {
  const bad = makeAnswer({ asked: "<img src=x>", first: ["<script>"], correct: "<b>" });
  const page = renderToStaticMarkup(
    <About run={makeDetails({ answers: [bad] })} marking={marking()} />,
  );

  expect(page).not.toMatch(/<img|<script|<b>/);
});

test("a mark shows as saved only when the Engine says so", () => {
  const sent = [
    { request: "a", answer: 3, odd: true },
    { request: "b", answer: 1, odd: false },
    { request: "c", answer: 7, odd: true },
  ];
  const before = { odd: [1], sent, problem: null };
  const answered = (request: string, status: "done" | "refused", why: string | null = null) => ({
    request,
    status,
    why,
    run: null,
    step: null,
  });

  expect(settle(before, [answered("other", "done")])).toBe(before);
  expect(settle(before, [answered("b", "done"), answered("a", "done")])).toEqual({
    odd: [3],
    sent: [sent[2]],
    problem: null,
  });
  expect(settle(before, [answered("c", "refused", "no such run")])).toEqual({
    odd: [1],
    sent: sent.slice(0, 2),
    problem: "no such run",
  });
});

test("the marks stand next to their own sample, in any order", () => {
  const run = makeDetails({
    answers: [makeAnswer({ asked: "one" }), makeAnswer({ asked: "two" })],
  });
  const show = (more: Partial<Marking>) => {
    const page = renderToStaticMarkup(<About run={run} marking={marking(more)} />);
    const samples = page.split("<tr").filter((part) => part.includes('class="asked"'));
    return Object.fromEntries(
      samples.map((part) => [
        /<bdi>(\w+)/.exec(part)?.[1],
        /class="odd".*?>([^<]+)</.exec(part)?.[1],
      ]),
    );
  };

  expect(show({ odd: [1] })).toEqual({ one: "Looks odd", two: "Marked as odd" });
  expect(show({ sent: [{ request: "a", answer: 0, odd: true }] })).toEqual({
    one: "Saving…",
    two: "Looks odd",
  });
});

test("every column has a name, and its meaning fits the run", () => {
  const page = renderToStaticMarkup(<About run={exam} marking={marking()} />);
  const [word, , result] = columnsOf(exam.answers);

  for (const { name, means } of columnsOf(exam.answers)) {
    expect(page).toMatch(new RegExp(`<th scope="col"><button[^>]*>${name}`));
    expect(means).not.toBe("");
  }
  expect(result?.means).toContain("in the top 12 or 9.");
  expect(word?.means).toContain("the correct translation");
  expect(columnsOf([makeAnswer({ kept: "other" })])[0]?.means).toContain("hide from the Engine");
});

test("a run that you stopped doesn't look like a broken one", () => {
  const stopped = makeDetails({ score: null, answers: [], tests: [], stopped: true });
  const page = renderToStaticMarkup(<About run={stopped} marking={marking()} />);

  expect(page).toContain("you stopped this run");
  expect(page).not.toContain("broke");
});
