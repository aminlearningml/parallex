import type { Answer } from "../shared/run.ts";
import type { Marks } from "./ask.ts";
import { type Chip, chipsOf } from "./samples.ts";

/** What an answer needs to show and change its mark. */
export type Marking = Marks & { off: boolean; mark: (answer: number, odd: boolean) => void };

/** The words that came first, and the correct one at its own place. */
export function Found({ answer }: { answer: Answer }) {
  return <Chips chips={chipsOf(answer)} />;
}

export function Chips({ chips }: { chips: Chip[] }) {
  return (
    <div className="first">
      {chips.map(({ place, word, correct }) => (
        <span key={word} className={correct ? "correct" : undefined}>
          {place}. <bdi>{word}</bdi>
        </span>
      ))}
    </div>
  );
}

/** `place`: where the answer stands in `answers` of its run. */
export function LooksOdd({ place, marking }: { place: number; marking: Marking }) {
  const odd = marking.odd.includes(place);
  const saving = marking.sent.some((mark) => mark.answer === place);
  return (
    <button
      type="button"
      className="odd"
      aria-pressed={odd}
      disabled={marking.off || saving}
      onClick={() => marking.mark(place, !odd)}
    >
      {saving ? "Saving…" : odd ? "Marked as odd" : "Looks odd"}
    </button>
  );
}
