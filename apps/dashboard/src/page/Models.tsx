import { useState } from "react";
import type { Engine } from "../shared/engine.ts";
import type { ModelTest, ModelTests, Needed, Score } from "../shared/reader.ts";
import { percent, timeOf } from "./graph.ts";
import { useLatest } from "./latest.ts";
import { ModelPopup } from "./ModelPopup.tsx";

/** The second view: can an AI model read Persian for us? */
export function Models({ engine }: { engine: Engine | null }) {
  const { found, lost } = useLatest<ModelTests>("/api/models", 3000);
  const [open, setOpen] = useState<string | null>(null);
  return (
    <>
      <h1>Can an AI model read Persian for us?</h1>
      <p className="quiet">
        Free models practice on sentences that linguists labeled. This is not the exam yet. Press a
        test to see more.
      </p>
      {lost && (
        <p className="problem" role="alert">
          The dashboard's server doesn't answer. Start it again, and this page continues by itself.
        </p>
      )}
      {engine?.state === "missing" && !lost && (
        <p className="problem">
          The Engine doesn't answer, and it marks the answers. So new ones don't show here yet.
        </p>
      )}
      {found && <Overview found={found} open={setOpen} />}
      {open && <ModelPopup key={open} id={open} close={() => setOpen(null)} />}
    </>
  );
}

const GROUPS = {
  first: "The first practice sentences",
  new: "New practice sentences",
};

export function Overview({ found, open }: { found: ModelTests; open: (id: string) => void }) {
  const { needed, tests, problem } = found;
  if (problem) return <p className="problem">{problem}</p>;
  if (!needed || tests.length === 0) {
    return <p className="card">There are no tests of AI models yet.</p>;
  }
  return (
    <>
      {tests
        .filter((test) => test.done < test.total)
        .map((test) => (
          <Going key={test.id} test={test} />
        ))}
      {(["new", "first"] as const).map((sentences) => {
        const these = tests.filter((test) => test.sentences === sentences);
        if (these.length === 0) return null;
        return (
          <section className="card" key={sentences}>
            <h2>
              {GROUPS[sentences]} ({these[0]?.total})
            </h2>
            {sentences === "new" && (
              <p className="small">
                A bit easier than the first ones, because we left out what linguists label in two
                ways. So don't compare the two graphs.
              </p>
            )}
            <Graphs tests={these} needed={needed} open={open} />
          </section>
        );
      })}
    </>
  );
}

const QUIET = 3 * 60_000; // A hard sentence can take a minute. After three, we say that it is quiet.

/** A test that is not finished: how far is it? */
export function Going({ test, now = Date.now() }: { test: ModelTest; now?: number }) {
  const { model, way, done, total, seconds, updated } = test;
  const busy = now - Date.parse(updated) < QUIET;
  const minutes = seconds === null ? null : Math.ceil(((total - done) * seconds) / 60);
  return (
    <section className="card going">
      <h2>
        <i className={`light ${busy ? "running" : "off"}`} />
        {busy ? `${model.name} is reading` : `${model.name} is not finished`}
      </h2>
      <p>How we ask: {way}</p>
      <progress value={done} max={total} aria-label="sentences read" />
      <p className="small">
        {done} of {total} sentences.{" "}
        {busy
          ? minutes !== null && `About ${minutes} ${minutes === 1 ? "minute" : "minutes"} left.`
          : `No new answer since ${timeOf(updated)}.`}
      </p>
    </section>
  );
}

type Shown = { tests: ModelTest[]; needed: Needed; open: (id: string) => void };

/** Two graphs over the same tests, because a model needs both. */
function Graphs({ tests, needed, open }: Shown) {
  return (
    <div className="scroll sized">
      <div className="models" style={{ minWidth: tests.length * 84, maxWidth: tests.length * 160 }}>
        <Bars
          title="It says yes: how often is that right?"
          tests={tests}
          needed={needed.right}
          pick={(test) => test.right}
          open={open}
        />
        <Bars
          title="Of all real verbs: how many did it find?"
          tests={tests}
          needed={needed.found}
          pick={(test) => test.found}
          open={open}
        />
        <Labels name="Model" tests={tests} label={(test) => test.model.name} />
        <Labels name="How we ask" tests={tests} label={(test) => test.way} />
      </div>
    </div>
  );
}

type BarsShown = {
  title: string;
  tests: ModelTest[];
  needed: number;
  pick: (test: ModelTest) => Score;
  open: (id: string) => void;
};

function Bars({ title, tests, needed, pick, open }: BarsShown) {
  return (
    <section>
      <h3>
        {title} <span className="small">We need {percent(needed)}</span>
      </h3>
      <ol className="bars" style={columns(tests)}>
        {tests.map((test) => {
          const score = pick(test);
          const name = `${test.model.name}, ${test.way}: ${inWords(score)}`;
          return (
            <li key={test.id}>
              <button
                type="button"
                title={name}
                aria-label={name}
                aria-haspopup="dialog"
                className={
                  test.result === "not finished"
                    ? "bar-of unfinished"
                    : score.enough
                      ? "bar-of right"
                      : "bar-of wrong"
                }
                onClick={() => open(test.id)}
              >
                <span className="space">
                  {score.share !== null && (
                    <span className="value" style={{ height: percent(score.share) }} />
                  )}
                  <span className="need" style={{ bottom: percent(needed) }} />
                </span>
                <strong>{score.share === null ? "–" : percent(score.share)}</strong>
                <span className="small">
                  {score.of
                    ? `${score.count} of ${score.of}`
                    : test.done
                      ? "no yes yet"
                      : "just started"}
                </span>
              </button>
            </li>
          );
        })}
      </ol>
    </section>
  );
}

export function inWords({ count, of, share }: Score): string {
  return share === null ? "no result yet" : `${count} of ${of} (${percent(share)})`;
}

const columns = (tests: ModelTest[]) => ({
  gridTemplateColumns: `repeat(${tests.length}, minmax(0, 1fr))`,
});

type LabelsShown = { name: string; tests: ModelTest[]; label: (test: ModelTest) => string };

/** The same label next to each other becomes one wide part, as in the graph of the runs. */
function Labels({ name, tests, label }: LabelsShown) {
  const parts: { start: number; count: number; label: string }[] = [];
  tests.forEach((test, start) => {
    const last = parts.at(-1);
    if (last?.label === label(test)) last.count++;
    else parts.push({ start, count: 1, label: label(test) });
  });
  return (
    <div className="labels">
      <strong>{name}</strong>
      <div className="parts" style={columns(tests)}>
        {parts.map((part) => (
          <span key={part.start} style={{ gridColumn: `span ${part.count}` }}>
            <span>{part.label}</span>
          </span>
        ))}
      </div>
    </div>
  );
}
