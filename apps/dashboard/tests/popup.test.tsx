import { renderToStaticMarkup } from "react-dom/server";
import { expect, test } from "vitest";
import type { Marking } from "../src/page/Answer.tsx";
import { settle } from "../src/page/ask.ts";
import type { Group } from "../src/page/groups.ts";
import { About, Popup, Steps } from "../src/page/Popup.tsx";
import {
  howWasItTested,
  inWords,
  notFoundInWords,
  whatHappened,
  whatNotFoundMeans,
  whatWasTested,
  whatWeExpected,
} from "../src/page/questions.ts";
import { AT_ONCE, chipsOf, columnsOf, nth, samplesAt, shuffle } from "../src/page/samples.ts";
import type { Run, Score } from "../src/shared/run.ts";
import { makeAnswer, makeDetails, makeRun } from "./example.ts";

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

test("the answers use the numbers of the run", () => {
  expect(whatWasTested(exam)).toMatch(/^20 words of ideas/);
  expect(howWasItTested(exam)).toContain("top 12 of 247, or top 9 of 191");
  expect(whatWeExpected(exam.score as Score)).toBe("We expected at least 14 of 20.");
  expect(whatHappened(exam.score as Score)).toBe("Failed: 11 of 20 right (55%)");
  expect(whatHappened({ ...(exam.score as Score), result: "not finished" })).toMatch(
    /^Not enough text to decide/,
  );
});

const waiting = { state: "waiting" as const, running: null, answered: [] };

function popup(id: string, ...runs: Run[]): string {
  const groups = runs.map((run): Group => [run]);
  return renderToStaticMarkup(
    <Popup id={id} groups={groups} engine={waiting} open={() => {}} close={() => {}} />,
  );
}

test("the reason is the title, also when nobody saved one", () => {
  expect(popup("a-run", makeRun())).toContain('<h2 id="dialog-title">to try it</h2>');
  expect(popup("a-run", makeRun({ reason: null }))).toContain(">No reason was saved</h2>");
  expect(popup("new")).toContain(">One moment</h2>");
  expect(
    renderToStaticMarkup(<About run={makeDetails({ addedLater: true })} marking={marking()} />),
  ).toContain("The reason was added later, from our notes.");
});

test("'Older' and 'Newer' are off at the ends", () => {
  const off = (page: string) =>
    [...page.matchAll(/<button[^>]*?(disabled="")?>(Older|Newer)</g)].map(([, no, name]) =>
      no ? `${name} off` : name,
    );
  const runs = ["a", "b", "c"].map((id) => makeRun({ id }));

  expect(off(popup("a", ...runs))).toEqual(["Older off", "Newer"]);
  expect(off(popup("b", ...runs))).toEqual(["Older", "Newer"]);
  expect(off(popup("c", ...runs))).toEqual(["Older", "Newer off"]);
  expect(off(popup("unknown", ...runs))).toEqual(["Older off", "Newer off"]);
  expect(
    off(renderToStaticMarkup(<Steps older={undefined} newer={undefined} open={() => {}} />)),
  ).toEqual(["Older off", "Newer off"]);
});

test("all wrong answers are there, but only five right ones", () => {
  const answers = Array.from({ length: 20 }, (_, n) =>
    makeAnswer({ asked: `word${n}`, mark: n < 8 ? "wrong" : "right" }),
  );
  const little = makeAnswer({ asked: "rare", mark: "not enough text", counts: false });
  const page = renderToStaticMarkup(
    <About run={makeDetails({ answers: [...answers, little] })} marking={marking()} />,
  );
  const [wrong = "", right = ""] = page.split("Some words it did find");

  expect(wrong).toContain("must be in the first 5. For these words it came later.");
  expect(wrong).toContain("It came 2nd");
  expect(wrong).toContain("should give <strong><bdi>good</bdi>");
  expect(wrong).not.toContain('class="correct"'); // "It came 2nd" says it already.
  expect(page).toContain("8 words the Engine did not find");
  expect(wrong.match(/class="asks"/g)).toHaveLength(8);
  expect(right.match(/class="asks"/g)).toHaveLength(5);
  expect(right).toContain("Too little text</h3><p><bdi>rare</bdi>");
  expect(
    renderToStaticMarkup(
      <About run={makeDetails({ answers: [makeAnswer()] })} marking={marking()} />,
    ),
  ).toContain("The Engine found every word");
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
    "1 of its 2 tests passed. 1 more had too little text, so they don't count.",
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

test("a run that broke says how far it came", () => {
  const page = renderToStaticMarkup(
    <About
      run={makeDetails({ score: null, answers: [], tests: [], step: "the other tests" })}
      marking={marking()}
    />,
  );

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
    const samples = page.split("<tr").filter((part) => part.includes('class="asks"'));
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

test("every column has a name and a meaning", () => {
  const answers = [makeAnswer(), makeAnswer({ asked: "other", mark: "wrong" })];
  const page = renderToStaticMarkup(<About run={makeDetails({ answers })} marking={marking()} />);

  for (const { name, means } of [...columnsOf("right"), ...columnsOf("wrong")]) {
    expect(page).toMatch(new RegExp(`<th scope="col"><button[^>]*>${name}`));
    expect(page).toContain(means);
  }
  const ids = [...page.matchAll(/ id="([^"]+)"/g)].map(([, id]) => id);
  expect(new Set(ids).size).toBe(ids.length);
});

test("an exam explains itself with its own rules", () => {
  expect(whatNotFoundMeans(exam, 1)).toMatch(/^20 words of ideas.*For this word it came later\.$/);
  expect(notFoundInWords(1)).toBe("1 word the Engine did not find");
});

test("a place in words", () => {
  expect([1, 2, 3, 4, 11, 12, 13, 21, 22, 101, 111].map(nth).join(" ")).toBe(
    "1st 2nd 3rd 4th 11th 12th 13th 21st 22nd 101st 111th",
  );
});

test("a run that you stopped doesn't look like a broken one", () => {
  const stopped = makeDetails({ score: null, answers: [], tests: [], stopped: true });
  const page = renderToStaticMarkup(<About run={stopped} marking={marking()} />);

  expect(page).toContain("You stopped this run");
  expect(page).not.toMatch(/Passed|Failed/);
  expect(page).not.toContain("broke");
});
