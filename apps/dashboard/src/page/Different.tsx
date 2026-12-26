import { useEffect, useRef } from "react";
import type { Run } from "../shared/run.ts";
import { type Attribute, alsoInWords, type Change, changesOf } from "./different.ts";
import { dayOf, nameOf, percent, shareOf, timeOf } from "./graph.ts";

type Shown = { runs: Run[]; chosen: Attribute | null; open: (id: string) => void };

/** The pressed row in words: where it changed, and the results before and after. */
export function Different({ runs, chosen, open }: Shown) {
  const box = useRef<HTMLElement>(null);
  useEffect(() => {
    if (chosen) box.current?.scrollIntoView({ block: "nearest" });
  }, [chosen]);

  if (!chosen) {
    return (
      <section className="different">
        <h2>What was different?</h2>
        <p>Press a row to see where it changed, and the results before and after.</p>
      </section>
    );
  }
  const changes = changesOf(runs, chosen);
  return (
    <section className="different" ref={box} aria-live="polite">
      <h2>{chosen.name}</h2>
      {chosen.note && <p>{chosen.note}</p>}
      {changes.length === 0 && <p>It was the same in every run.</p>}
      <ol>
        {changes.map((change) => (
          <One key={change.at.id} change={change} open={open} />
        ))}
      </ol>
    </section>
  );
}

function One({ change, open }: { change: Change; open: (id: string) => void }) {
  const { at, from, to, before, after, also } = change;
  return (
    <li>
      <h3>
        {from} → {to}
      </h3>
      <p className="small">
        Since {dayOf(at.date)}, {timeOf(at.date)}
      </p>
      {before && after ? (
        <>
          <div className="pair">
            <Side name="Before" run={before} open={open} />
            <Side name="After" run={after} open={open} />
          </div>
          <p>{alsoInWords(also)}</p>
        </>
      ) : (
        <p>There is no result {before ? "after" : "before"} this change to compare with.</p>
      )}
    </li>
  );
}

function Side({ name, run, open }: { name: string; run: Run; open: (id: string) => void }) {
  const { score, tooLittle } = run;
  if (!score) return null;
  return (
    <button
      type="button"
      className={`side ${score.result.replace(" ", "-")}`}
      aria-haspopup="dialog"
      onClick={() => open(run.id)}
    >
      <span className="small">
        {name}: {nameOf(run)}, {timeOf(run.date)}
      </span>
      <strong>
        {score.right} of {score.counted} right ({percent(shareOf(score))})
      </strong>
      {tooLittle > 0 && <span className="small">{tooLittle} more had too little text</span>}
    </button>
  );
}
