import { useEffect, useState } from "react";
import type { Engine } from "../shared/engine.ts";
import type { Run } from "../shared/run.ts";
import type { Stretch, WrongWord, Wrong as WrongWords } from "../shared/wrong.ts";
import { Found, LooksOdd, type Marking } from "./Answer.tsx";
import { dayOf, timeOf } from "./graph.ts";
import { useMarking } from "./marking.ts";

/** The words that are wrong in the newest practice run, and how they did before. */
export function Wrong({ runs, engine }: { runs: Run[]; engine: Engine }) {
  const [found, setFound] = useState<WrongWords | null>(null);
  const [lost, setLost] = useState(false);
  const { marking, saved } = useMarking(found?.run.id ?? null, engine);
  // Ask again when there is a new result, or when the Engine has done something, such as a mark.
  const results = runs.filter((run) => run.score !== null).length;
  const last = engine.answered[0]?.request;
  // biome-ignore lint/correctness/useExhaustiveDependencies: these two are the reasons to ask again
  useEffect(() => {
    const stop = new AbortController();
    fetch("/api/wrong", { signal: stop.signal })
      .then(async (answer) => {
        if (!answer.ok) throw new Error(answer.statusText);
        const now: WrongWords | null = await answer.json();
        setFound(now);
        setLost(false);
        if (now) saved(now.odd);
      })
      .catch(() => {
        if (!stop.signal.aborted) setLost(true);
      });
    return () => stop.abort();
  }, [results, last, saved]);

  if (lost) {
    return (
      <p className="problem" role="alert">
        We can't show which words are wrong now, because the server gave no answer.
      </p>
    );
  }
  return found && <WrongList found={found} marking={marking} />;
}

export function WrongList({ found, marking }: { found: WrongWords; marking: Marking }) {
  const { run, runs, stretches, words } = found;
  return (
    <section className="card">
      <h2>{titleOf(words.length)}</h2>
      <p className="quiet about">
        In the newest practice run, {dayOf(run.date)}, {timeOf(run.date)}.
        {words.length > 0 &&
          " The squares go from old to new. Runs in a row with the same answers share one square."}
      </p>
      {words.length > 0 && (
        <>
          <div className="legend">
            <span>
              <i className="square wrong" />
              wrong
            </span>
            <span>
              <i className="square right" />
              right
            </span>
            <span>
              <i className="square not-enough-text" />
              not enough text
            </span>
            {words.some((word) => word.history.includes(null)) && (
              <span>
                <i className="square not-tested" />
                not tested
              </span>
            )}
          </div>
          {words.some(({ answer }) => answer.first === null) && (
            <p className="small">This old run didn't save what else came first.</p>
          )}
          {marking.off && <p className="small">To mark a word as odd, first turn the Engine on.</p>}
          {marking.problem && <p role="alert">The mark was not saved. {marking.problem}</p>}
          <ul className="wrong-now">
            {words.map((word) => (
              <Word
                key={`${word.answer.asked} ${word.answer.correct}`}
                word={word}
                runs={runs}
                stretches={stretches}
                marking={marking}
              />
            ))}
          </ul>
        </>
      )}
    </section>
  );
}

function titleOf(count: number): string {
  if (count === 0) return "No word is wrong now";
  return count === 1 ? "The word that is wrong now" : `The ${count} words that are wrong now`;
}

type OneWord = { word: WrongWord; runs: number; stretches: Stretch[]; marking: Marking };

function Word({ word, runs, stretches, marking }: OneWord) {
  const { answer, at, history, times } = word;
  return (
    <li className="wrong">
      <div className="asked">
        <strong>
          <bdi>{answer.asked}</bdi>
        </strong>
        <span className="small">
          correct: <bdi>{answer.correct}</bdi>
        </span>
      </div>
      <div className="history">
        <span className="squares" aria-hidden="true">
          {stretches.map((stretch, n) => {
            const mark = history[n] ?? "not tested";
            return (
              <i
                key={stretch.from}
                className={`square ${mark.replaceAll(" ", "-")}`}
                title={`${whenOf(stretch)}: ${mark}`}
              />
            );
          })}
        </span>
        <span className="small">{oftenOf(times, runs)}</span>
      </div>
      <Found answer={answer} />
      <LooksOdd place={at} marking={marking} />
    </li>
  );
}

function whenOf({ from, to, runs }: Stretch): string {
  const start = `${dayOf(from)}, ${timeOf(from)}`;
  return runs === 1 ? start : `${start} to ${dayOf(to)}, ${timeOf(to)} (${runs} runs)`;
}

export function oftenOf(times: number, runs: number): string {
  if (runs === 1) return "wrong in the only run";
  return times === runs ? `wrong in all ${runs} runs` : `wrong in ${times} of ${runs} runs`;
}
