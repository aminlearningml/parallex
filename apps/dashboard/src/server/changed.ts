// Which words got another mark than in an older run? It only compares what the Engine already marked.

import type { ChangedWords, Details, Mark } from "../shared/run.ts";
import { isAbout } from "./wrong.ts";

export function changedWords(before: Details, after: Details): ChangedWords {
  const now = (mark: Mark) =>
    after.answers
      .filter((answer) => {
        const old = before.answers.find(isAbout(answer));
        // The same words as in the score of the run.
        const isInScore = answer.counts || mark === "not enough text";
        return isInScore && answer.mark === mark && old !== undefined && old.mark !== mark;
      })
      .map(({ asked }) => asked);
  return { nowRight: now("right"), nowWrong: now("wrong"), nowTooLittle: now("not enough text") };
}
