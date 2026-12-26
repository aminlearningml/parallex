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

/** The columns of the samples, and what each one means. */
export function columnsOf(answers: Answer[]): { name: string; means: string }[] {
  const hidden = answers.some((answer) => answer.kept !== null);
  const top = [...new Set(answers.map((answer) => answer.needed_place))].join(" or ");
  return [
    {
      name: "Word",
      means: hidden
        ? "The word that the Engine gets. Under it is one of its translations, which we hide from the Engine."
        : "The word that the Engine gets. Under it is the correct translation, from our own list.",
    },
    {
      name: "What the Engine found",
      means:
        "The words that came first, the best one on the left. The number is the place. The word on a dark background is the correct one. If it came later, we show it at the end, with its place.",
    },
    {
      name: "Result",
      means: `"Right" means that the correct word came in the top ${top}. With "not enough text", the Engine saw the word too rarely, so the answer doesn't count.`,
    },
    {
      name: "Your mark",
      means:
        "Does an answer look odd to you, even a right one? Mark it, so we can look at it later. The result stays the same.",
    },
  ];
}
