import { useLayoutEffect, useRef } from "react";
import type { Run } from "../shared/run.ts";
import { ATTRIBUTES, type Attribute, partsOf } from "./different.ts";
import {
  dayOf,
  fromTop,
  groupInWords,
  HEIGHT,
  lowest,
  percent,
  shareOf,
  ticks,
  timeOf,
} from "./graph.ts";
import { type Group, groupsOf, timesOf } from "./groups.ts";

/** Wide enough to read the reason under a dot. We never measure the text, because browsers do that differently. */
const COLUMN = 96;

type Shown = {
  runs: Run[];
  /** Opens one run. */
  open: (id: string) => void;
  /** The run that the Engine is doing now. */
  now: string | null;
  /** The attribute whose row is pressed. */
  chosen: Attribute | null;
  choose: (attribute: Attribute) => void;
};

/** One dot for each run that found something new, from old to new, a black line for what we expected, and the attributes. */
export function Graph({ runs, open, now, chosen, choose }: Shown) {
  const groups = groupsOf(runs);
  // In a group every attribute is the same, so its first run can stand for all of them.
  const firsts = groups.map(([first]) => first);
  const starts = chosen ? partsOf(firsts, chosen).map((part) => part.start) : [];
  const low = lowest(runs);
  const box = useRef<HTMLDivElement>(null);
  // With many runs the graph is wider than the page. The newest one matters most, so we start there.
  // biome-ignore lint/correctness/useExhaustiveDependencies: again when a run is added
  useLayoutEffect(() => {
    if (box.current) box.current.scrollLeft = box.current.scrollWidth;
  }, [runs.length]);

  return (
    <div className="graph">
      <div className="ticks" aria-hidden="true" style={{ height: HEIGHT }}>
        {ticks(low).map((share) => (
          <span key={share} style={{ top: fromTop(share, low) }}>
            {percent(share)}
          </span>
        ))}
      </div>
      <div className="scroll" ref={box}>
        <div style={{ minWidth: groups.length * COLUMN }}>
          <ol className="runs">
            {ticks(low).map((share) => (
              <li
                key={share}
                className="line"
                aria-hidden="true"
                style={{ top: fromTop(share, low) }}
              />
            ))}
            {groups.map((group, n) => {
              const [run] = group;
              const day = dayOf(run.date);
              const before = firsts[n - 1];
              const words = groupInWords(group, timesOf(group));
              return (
                <li key={run.id} className={n > 0 && starts.includes(n) ? "run changed" : "run"}>
                  <button
                    type="button"
                    id={dotOf(run)}
                    title={words}
                    aria-label={words}
                    aria-haspopup="dialog"
                    onClick={() => open(run.id)}
                  >
                    <span className="column" style={{ height: HEIGHT }}>
                      <Dot run={run} low={low} now={run.id === now} />
                    </span>
                    <span className="under">
                      <span>
                        {before && dayOf(before.date) === day ? "" : `${day}, `}
                        {timeOf(run.date)}
                      </span>
                      <strong>{tagOf(group)}</strong>
                    </span>
                    <span className="why">{run.reason}</span>
                  </button>
                </li>
              );
            })}
          </ol>
          <div className="rows">
            {ATTRIBUTES.map((attribute) => (
              <Row
                key={attribute.name}
                attribute={attribute}
                runs={firsts}
                on={attribute === chosen}
                choose={() => choose(attribute)}
              />
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

/** The name of a dot in the page, so we can go back to it. */
export function dotOf({ id }: Run): string {
  return `dot-${id}`;
}

/** What stands under the time of a dot. */
function tagOf(group: Group): string {
  if (group[0].kind !== "practice") return "Exam";
  return group.length > 1 ? timesOf(group) : "";
}

/** One attribute. Each part is as wide as its runs, so it stands right under their dots. */
function Row(props: { attribute: Attribute; runs: Run[]; on: boolean; choose: () => void }) {
  const { attribute, runs, on, choose } = props;
  return (
    <button type="button" className="row" aria-pressed={on} onClick={choose}>
      <strong className="name">{attribute.name}</strong>
      <span
        className="parts"
        style={{ gridTemplateColumns: `repeat(${runs.length}, minmax(0, 1fr))` }}
      >
        {partsOf(runs, attribute).map(({ start, count, label }) => (
          <span key={start} style={{ gridColumn: `span ${count}` }}>
            <span>{label}</span>
          </span>
        ))}
      </span>
    </button>
  );
}

function Dot({ run, low, now }: { run: Run; low: number; now: boolean }) {
  if (!run.score) return <span className="no-result">{now ? "running" : "no result"}</span>;
  const share = shareOf(run.score);
  const top = fromTop(share, low);
  const expected = fromTop(run.score.expected.share, low);
  // The Engine decides what passed. We only give it a color.
  const color = run.score.result.replace(" ", "-");
  const shape = run.kind === "practice" ? "circle" : "diamond";
  const covered = Math.abs(top - expected) < 12 ? " covered" : "";
  return (
    <span className={color}>
      <span
        className="stem"
        style={{ top: Math.min(top, expected), height: Math.abs(top - expected) }}
      />
      <span className={`expected${covered}`} style={{ top: expected }} />
      <span className={`dot ${shape}`} style={{ top }} />
      <span
        className={`share ${share < run.score.expected.share ? "below" : "above"}`}
        style={{ top }}
      >
        {percent(share)}
        <span className="count">
          {run.score.right} of {run.score.counted}
        </span>
      </span>
    </span>
  );
}
