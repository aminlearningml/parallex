// The Owner's six questions, answered for one run. Every number comes from the files of the run.

import type { Details } from "../shared/run.ts";
import { expectedOf, percent, shareOf } from "./graph.ts";

export function whatFor({ reason, addedLater }: Details): string {
  if (!reason) return "Nobody wrote it down.";
  return addedLater ? `${reason} (Added later, from our notes.)` : reason;
}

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

function neededOf({ needed_place, choices }: Details["answers"][number]): string {
  return choices ? `top ${needed_place} of ${choices}` : `top ${needed_place}`;
}

export function whatWeExpected({ score }: Details): string {
  if (!score) return "";
  const { expected } = score;
  return expected.right === null
    ? `${percent(expected.share)} right`
    : `${expectedOf(score)} right`;
}

export function whatHappened({ score }: Details): string {
  if (!score) return "";
  return `${score.right} of ${score.counted} right (${percent(shareOf(score))})`;
}

/** What the numbers don't show: the other tests of this run, and the words that don't count. */
export function inWords({ score, tests, answers }: Details): string {
  if (!score) return "";
  const said = [];
  if (score.result === "passed") said.push("The run passed.");
  if (score.result === "failed") said.push("The run failed.");
  if (score.result === "not finished") said.push("There was not enough text to decide.");
  const unclear = answers.filter((answer) => answer.mark === "not enough text").length;
  if (unclear) said.push(`${unclear} more had too little text, so they don't count.`);
  const good = tests.filter((test) => test.result === "passed").length;
  if (tests.length > 1) said.push(`${good} of its ${tests.length} tests passed.`);
  return said.join(" ");
}
