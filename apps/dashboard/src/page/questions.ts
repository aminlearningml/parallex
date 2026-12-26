// The Owner's six questions, answered for one run. Every number comes from the files of the run.

import type { Details, Score } from "../shared/run.ts";
import { expectedOf, percent, shareOf } from "./graph.ts";

export function whatWasTested({ kind, answers, score }: Details): string {
  if (kind === "practice")
    return `${answers.length || "The"} word pairs that we know, such as dog and سگ.`;
  if (kind === "exam") {
    return `${score?.counted ?? "The"} words of ideas that need several words, as heart needs قلب and دل.`;
  }
  const easy = answers.filter((answer) => answer.part === "easy").length;
  return `${score?.counted ?? "The"} everyday words that were never used in practice, and ${easy || "some"} easy ideas.`;
}

export function howWasItTested({ kind, answers }: Details): string {
  const needed = [...new Set(answers.map(neededOf))].join(", or ");
  if (kind === "exam") {
    return `One word does two jobs, so it has two translations. We hide one, and the Engine tries every other word in its place. The hidden word must come in the ${needed || "top"}.`;
  }
  return `For each English word, the Engine ranks the Persian words by how alike they are used. It is right when the correct word is in the ${needed || "top"}.`;
}

/** The words that the Engine did not find: how many, and what that means. */
export function notFoundInWords(count: number): string {
  if (count === 0) return "The Engine found every word";
  return `${count} ${count === 1 ? "word" : "words"} the Engine did not find`;
}

export function whatNotFoundMeans(run: Details, count: number): string {
  const places = [...new Set(run.answers.map(({ needed_place }) => needed_place))].join(" or ");
  const how =
    run.kind === "practice"
      ? `We give the Engine an English word. It lists Persian words, with the one that is used most like it first. The right Persian word must be in the first ${places}.`
      : `${whatWasTested(run)} ${howWasItTested(run)}`;
  if (count === 0) return how;
  return `${how} For ${count === 1 ? "this word" : "these words"} it came later.`;
}

function neededOf({ needed_place, choices }: Details["answers"][number]): string {
  return choices ? `top ${needed_place} of ${choices}` : `top ${needed_place}`;
}

export function whatWeExpected(score: Score): string {
  return `We expected at least ${expectedOf(score)}.`;
}

export function whatHappened(score: Score): string {
  const { result, right, counted } = score;
  const happened = `${right} of ${counted} right (${percent(shareOf(score))})`;
  if (result === "not finished") return `Not enough text to decide: ${happened}`;
  return `${result === "passed" ? "Passed" : "Failed"}: ${happened}`;
}

/** What the numbers don't show: the other tests of this run, and the words that don't count. */
export function inWords({ tests, tooLittle }: Details): string {
  const said = [];
  const good = tests.filter((test) => test.result === "passed").length;
  if (tests.length > 1) said.push(`${good} of its ${tests.length} tests passed.`);
  if (tooLittle) said.push(`${tooLittle} more had too little text, so they don't count.`);
  return said.join(" ");
}
