import { useEffect, useRef, useState } from "react";
import type { Answer, Details } from "../shared/run.ts";
import { dayOf, nameOf, percent, shareOf, timeOf } from "./graph.ts";
import {
  howWasItTested,
  inWords,
  whatFor,
  whatHappened,
  whatWasTested,
  whatWeExpected,
} from "./questions.ts";
import { chipsOf, samplesAt, shuffle } from "./samples.ts";

/** Opens over the graph. The browser's own <dialog> handles Escape and keeps the focus inside. */
export function Popup({ id, close }: { id: string; close: () => void }) {
  const box = useRef<HTMLDialogElement>(null);
  const [run, setRun] = useState<Details | null>(null);
  const [problem, setProblem] = useState<string | null>(null);

  useEffect(() => {
    if (!box.current?.open) box.current?.showModal();
    const stop = new AbortController();
    fetch(`/api/runs/${encodeURIComponent(id)}`, { signal: stop.signal })
      .then(async (answer) => {
        const found = await answer.json();
        if (answer.ok) setRun(found);
        else setProblem(found.problem);
      })
      .catch(() => {
        if (!stop.signal.aborted) setProblem("The dashboard's server doesn't answer.");
      });
    return () => stop.abort();
  }, [id]);

  return (
    // biome-ignore lint/a11y/useKeyWithClickEvents: with the keyboard, Escape closes it
    <dialog
      ref={box}
      aria-labelledby="popup-title"
      onClose={close}
      onClick={(event) => event.target === box.current && box.current.close()}
    >
      <header>
        <div>
          <span className="small">{run && `${dayOf(run.date)}, ${timeOf(run.date)}`}</span>
          <h2 id="popup-title">{run ? nameOf(run) : "One moment"}</h2>
        </div>
        <button type="button" className="plain" onClick={() => box.current?.close()}>
          Close
        </button>
      </header>
      {problem && <p role="alert">{problem}</p>}
      {run && <About run={run} />}
    </dialog>
  );
}

/** The six answers, and then random samples. */
export function About({ run }: { run: Details }) {
  return (
    <>
      <dl className="six">
        <dt>What for?</dt>
        <dd>{whatFor(run)}</dd>
        <dt>What was tested?</dt>
        <dd>{whatWasTested(run)}</dd>
        <dt>How?</dt>
        <dd>{howWasItTested(run)}</dd>
      </dl>
      {run.score ? (
        <>
          <Outcome run={run} score={run.score} />
          <Samples answers={run.answers} />
        </>
      ) : (
        <p>There is no result: the run is still going, or it broke halfway.</p>
      )}
      <p className="small">{smallPrint(run)}</p>
    </>
  );
}

function Outcome({ run, score }: { run: Details; score: NonNullable<Details["score"]> }) {
  const failed = run.tests.filter((test) => test.result !== "passed");
  return (
    <section className={`outcome ${score.result.replace(" ", "-")}`}>
      <dl className="numbers">
        <div>
          <dt>We expected at least</dt>
          <dd>{whatWeExpected(run)}</dd>
        </div>
        <div>
          <dt>What happened</dt>
          <dd className="happened">{whatHappened(run)}</dd>
        </div>
      </dl>
      <div className="bar" aria-hidden="true">
        <span className="filled" style={{ width: percent(shareOf(score)) }} />
        <span className="needed" style={{ left: percent(score.expected.share) }} />
      </div>
      <p>{inWords(run)}</p>
      {run.tests.length > 1 && failed.length > 0 && (
        <ul>
          {failed.map((test) => (
            <li key={test.name}>
              {test.name}: <strong>{test.result}</strong>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

function Samples({ answers }: { answers: Answer[] }) {
  const [mixed, setMixed] = useState(() => shuffle(answers));
  const [turn, setTurn] = useState(0);
  const [onlyWrong, setOnlyWrong] = useState(false);
  const shown = samplesAt(mixed, turn, onlyWrong);
  const start = (wrong: boolean) => {
    setOnlyWrong(wrong);
    setMixed(shuffle(answers));
    setTurn(0);
  };
  return (
    <section>
      <div className="choose">
        <h3>Random samples</h3>
        <label>
          <input
            type="checkbox"
            checked={onlyWrong}
            onChange={(event) => start(event.target.checked)}
          />
          only wrong ones
        </label>
        <button type="button" className="plain" onClick={() => setTurn(turn + 1)}>
          Show others
        </button>
      </div>
      <p className="small">
        The number is the place in the Engine's ranking. The colored word is the correct one.
        {answers.some((answer) => answer.first === null) &&
          " This old run didn't save what else came first."}
      </p>
      <ul className="samples" aria-live="polite">
        {shown.map((answer) => (
          <Sample key={`${answer.asked} ${answer.correct}`} answer={answer} />
        ))}
        {shown.length === 0 && <li>There are no wrong answers in this run.</li>}
      </ul>
    </section>
  );
}

function Sample({ answer }: { answer: Answer }) {
  return (
    <li className={answer.mark.replaceAll(" ", "-")}>
      <div className="asked">
        <strong>
          <bdi>{answer.asked}</bdi>
        </strong>
        <span className="small">
          {answer.kept ? "hidden" : "correct"}: <bdi>{answer.correct}</bdi>
        </span>
      </div>
      <div className="first">
        {chipsOf(answer).map(({ place, word, correct }) => (
          <span key={word} className={correct ? "correct" : undefined}>
            {place}. <bdi>{word}</bdi>
          </span>
        ))}
      </div>
      <div className="mark">
        {answer.mark}
        {!answer.counts && answer.mark !== "not enough text" && (
          <span className="small">
            {answer.part === "easy" ? "easy idea, counted apart" : "extra word, doesn't count"}
          </span>
        )}
      </div>
    </li>
  );
}

function smallPrint({ seconds, attributes, code, wordLists }: Details): string {
  const words = attributes.words_in_the_texts;
  const size = (count: number | null) =>
    count === null ? "an unknown number of" : count.toLocaleString("en-GB");
  const took = seconds === null ? "" : `It took ${seconds} seconds. `;
  return `${took}The texts had ${size(words.en)} English and ${size(words.fa)} Persian words. Code ${code}, word lists ${wordLists}.`;
}
