// How the Engine came to its answer for a few practice words, step by step.

import type { Score } from "./run.ts";

export type Uses = { uses: number; sites: number; self_match: number };

/** The names are the same as in contracts/followed.schema.json. */
export type Word = {
  asked: string;
  correct: string;
  place: number;
  en: Uses;
  fa: Uses;
  /** The Persian words that came first, and the correct one if it came later. */
  compared: { word: string; place: number; score: number }[];
  /** Some bridge words, compared with chance. `share` is a part of the uses. */
  near: { bridge: string; share: number; by_chance: number; times: number }[];
  /** Some bridge words, in both languages. `others` has one number for each word in `compared`. */
  bridge: { en: string; fa: string; strength: number; others: Record<string, number> }[];
};

type Texts = { words: number; version: string; license: string; origin: string };

export type FollowedRun = {
  texts: { en: Texts; fa: Texts };
  window: number;
  bridge_words: number;
  choices: number;
  needed_place: number;
  needed_self_match: number;
  words: Word[];
};

/** Notes about the words, written by hand. They are private, because they tell how practice went. */
export type Notes = {
  english: Record<string, string>;
  words: Record<string, WordNotes>;
};
export type WordNotes = {
  /** The notes only hold while this word comes first, and the answer is right or wrong. */
  when: { first: string; right: boolean };
  chance?: string;
  compare?: string;
  answer?: string;
};

/** What the server sends. `followed` is null when no practice run has it yet. */
export type Followed = {
  followed: (FollowedRun & { date: string; score: Score }) | null;
  notes: Notes | null;
  /** A file that we can't show. */
  problem: string | null;
};
