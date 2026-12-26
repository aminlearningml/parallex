// Which answers the pop-up shows. By chance, so nobody picks only the good ones.

import type { Answer } from "../shared/run.ts";

export const AT_ONCE = 5;

/** The same list in a random order. Every order is equally likely (the Fisher-Yates shuffle). */
export function shuffle<T>(list: readonly T[], random: () => number = Math.random): T[] {
  const mixed = [...list];
  for (let last = mixed.length - 1; last > 0; last--) {
    const other = Math.floor(random() * (last + 1));
    [mixed[last], mixed[other]] = [mixed[other] as T, mixed[last] as T];
  }
  return mixed;
}

/** We walk through a mixed list, so "Show others" never repeats one before all were shown. */
export function samplesAt<T extends { mark: string }>(
  mixed: T[],
  turn: number,
  onlyWrong: boolean,
): T[] {
  const list = onlyWrong ? mixed.filter((answer) => answer.mark === "wrong") : mixed;
  const turns = Math.max(1, Math.ceil(list.length / AT_ONCE));
  const start = (turn % turns) * AT_ONCE;
  return list.slice(start, start + AT_ONCE);
}

export type Chip = { place: number; word: string; correct: boolean };

/** The words that came first, with the correct one at its own place. */
export function chipsOf({ first, correct, place }: Answer): Chip[] {
  const others = (first ?? [])
    .map((word, n) => ({ place: n + 1, word, correct: false }))
    .filter(({ word }) => word !== correct);
  return [...others, { place, word: correct, correct: true }].sort((a, b) => a.place - b.place);
}

/** The words that came first, without the correct one. */
export function othersOf(answer: Answer): Chip[] {
  return chipsOf(answer).filter(({ correct }) => !correct);
}

/** "8th" */
export function nth(place: number): string {
  const teen = place % 100 > 10 && place % 100 < 14;
  const ending = teen ? "th" : (["th", "st", "nd", "rd"][place % 10] ?? "th");
  return `${place}${ending}`;
}

/** The columns of the words that it found, or that it did not find, and what each one means. */
export function columnsOf(mark: "right" | "wrong"): { name: string; means: string }[] {
  return [
    {
      name: "Word",
      means:
        "The word that the Engine gets, the correct translation from our own list, and the place where the Engine put it.",
    },
    {
      name: "What the Engine put first",
      means:
        mark === "right"
          ? "The words that came first, the best one on the left. The number is the place. The word on a blue background is the correct one."
          : "The words that came first, the best one on the left. The number is the place. The correct word came later, so it is not here.",
    },
    {
      name: "Your mark",
      means:
        "Does an answer look odd to you, even a right one? Mark it, so we can look at it later. The result stays the same.",
    },
  ];
}
