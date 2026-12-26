// "How it works": does the page show what the run saved, and nothing more?

import { writeFile } from "node:fs/promises";
import { join } from "node:path";
import { renderToStaticMarkup } from "react-dom/server";
import { beforeAll, expect, test } from "vitest";
import { Explained, noteOf } from "../src/page/How.tsx";
import { type Seen, STEPS } from "../src/page/steps.tsx";
import { makeApp } from "../src/server/app.ts";
import { type Formats, readFormats } from "../src/server/runs.ts";
import type { Followed, FollowedRun, Notes, Word } from "../src/shared/followed.ts";
import { CONTRACTS, example, makeData } from "./example.ts";

let formats: Formats;
let run: FollowedRun;
let notes: Notes;
let dog: Word;
let river: Word;
beforeAll(async () => {
  formats = await readFormats(CONTRACTS);
  run = (await example("followed")) as unknown as FollowedRun;
  notes = (await example("word-notes")) as unknown as Notes;
  [dog, river] = run.words as [Word, Word];
});

async function practice(date: string, more: Record<string, object | string> = {}) {
  return {
    "run.json": { ...(await example("practice.run")), date },
    "answers.json": await example("practice.answers"),
    ...more,
  };
}

async function ask(data: string): Promise<Followed> {
  return (await makeApp(data, formats).request("http://localhost/api/followed")).json();
}

const DAY = (day: number) => `2026-01-0${day}T00:00:00+00:00`;

test("the newest practice run that saved its steps is shown", async () => {
  const newer = { ...run, bridge_words: 77 };
  const data = await makeData({
    "a-newest": await practice(DAY(3)),
    "b-old": await practice(DAY(1), { "followed.json": run }),
    "c-newer": await practice(DAY(2), { "followed.json": newer }),
  });

  const { followed, problem } = await ask(data);

  expect(problem).toBeNull();
  expect(followed).toMatchObject({ date: DAY(2), bridge_words: 77 });
});

test("an exam is never followed", async () => {
  const exam = {
    "run.json": await example("exam.run"),
    "answers.json": await example("exam.answers"),
    "followed.json": run,
  };

  expect((await ask(await makeData({ exam }))).followed).toBeNull();
});

test("without a file, the page says what to do", async () => {
  const found = await ask(await makeData({ "a-run": await practice(DAY(1)) }));

  expect(found).toEqual({ followed: null, notes: null, problem: null });
  expect(renderToStaticMarkup(<Explained found={found} />)).toContain("New run");
});

test("a broken file is named", async () => {
  const runs = { "a-run": await practice(DAY(1), { "followed.json": "{}" }) };

  expect((await ask(await makeData(runs))).problem).toContain("followed.json");
});

test("the notes are read from the data folder", async () => {
  const data = await makeData({});
  await writeFile(join(data, "word-notes.json"), JSON.stringify(notes));

  expect((await ask(data)).notes).toEqual(notes);
});

test("a note only shows while it is true", () => {
  const note = notes.words.river;
  expect(noteOf(river, run, notes)).toEqual(note);
  expect(noteOf(dog, run, notes)).toBeNull(); // Nobody wrote one.
  expect(noteOf({ ...river, place: 2 }, run, notes)).toBeNull(); // It goes right now.
  const [first, second, ...others] = river.compared as [never, never];
  const mixed = { ...river, compared: [second, first, ...others] };
  expect(noteOf(mixed, run, notes)).toBeNull(); // Another word comes first.
});

const seen = (word: Word, more: Partial<Seen> = {}): Seen => ({
  run,
  word,
  notes,
  note: noteOf(word, run, notes),
  chosen: null,
  choose: () => {},
  ...more,
});
const draw = (step: number, now: Seen) => renderToStaticMarkup(STEPS[step]?.show(now));

test("a word cannot be a clue for itself", () => {
  const itself = { ...dog, bridge: [{ en: "dog", fa: "سگ", strength: 9.9, others: {} }] };

  expect(draw(4, seen(itself))).toContain("hidden in this test");
  expect(draw(4, seen(dog, { chosen: "باران" }))).not.toContain("hidden in this test");
});

test("a wrong word shows its place, and the note about it", () => {
  const page = draw(5, seen(river));
  expect(page).toContain("What we think happened");
  expect(page).toContain(notes.words.river?.answer);
  expect(page).toContain("9. ");

  const without = draw(5, seen(river, { note: null }));
  expect(without).not.toContain("What we think happened");
  expect(without).toContain("is number 9");
});

test("a right word is right", () => {
  const page = draw(5, seen(dog));
  expect(page).toContain("Right.");
  expect(page).not.toContain("Wrong.");
});

test("no step needs a note, an example or a neighbour", () => {
  const bare = { ...dog, asked: "unknown", near: [], bridge: [] };
  for (const step of STEPS.keys()) {
    expect(draw(step, seen(bare, { notes: null, note: null }))).not.toBe("");
  }
});
