import { useEffect, useState } from "react";
import type { Engine } from "../shared/engine.ts";
import type { Answer, Details } from "../shared/run.ts";
import { ask, type Marks, settle } from "./ask.ts";
import { Dialog } from "./Dialog.tsx";
import { dayOf, nameOf, percent, shareOf, timeOf } from "./graph.ts";
import {
  howWasItTested,
  inWords,
  whatFor,
  whatHappened,
  whatWasTested,
  whatWeExpected,
} from "./questions.ts";
import { chipsOf, columnsOf, samplesAt, shuffle } from "./samples.ts";

/** What the samples need to show and change the marks. */
export type Marking = Marks & { off: boolean; mark: (answer: number, odd: boolean) => void };

/** Opens over the graph. */
export function Popup({ id, engine, close }: { id: string; engine: Engine; close: () => void }) {
  const [run, setRun] = useState<Details | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const [marks, setMarks] = useState<Marks>({ odd: [], sent: [], problem: null });

  useEffect(() => {
    const stop = new AbortController();
    fetch(`/api/runs/${encodeURIComponent(id)}`, { signal: stop.signal })
      .then(async (answer) => {
        const found = await answer.json();
        if (!answer.ok) return setProblem(found.problem);
        setRun(found);
        setMarks({ odd: found.odd, sent: [], problem: null });
      })
      .catch(() => {
        if (!stop.signal.aborted) setProblem("The dashboard's server doesn't answer.");
      });
    return () => stop.abort();
  }, [id]);
  useEffect(() => setMarks((before) => settle(before, engine.answered)), [engine.answered]);

  const mark = async (answer: number, odd: boolean) => {
    try {
      const request = await ask({ kind: "mark", run: id, answer, odd });
      setMarks((now) => ({ ...now, sent: [...now.sent, { request, answer, odd }], problem: null }));
    } catch (error) {
      setMarks((now) => ({ ...now, problem: (error as Error).message }));
    }
  };
  return (
    <Dialog
      title={run ? nameOf(run) : "One moment"}
      above={run ? `${dayOf(run.date)}, ${timeOf(run.date)}` : undefined}
      close={close}
    >
      {problem && <p role="alert">{problem}</p>}
      {run && <About run={run} marking={{ ...marks, off: engine.state === "off", mark }} />}
    </Dialog>
  );
}

/** The six answers, and then random samples. */
export function About({ run, marking }: { run: Details; marking: Marking }) {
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
          <Samples answers={run.answers} marking={marking} />
        </>
      ) : (
        <p>
          There is no result: the run is still going, or it broke halfway.
          {run.step && ` The last step it reached: ${run.step}.`}
        </p>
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

function Samples({ answers, marking }: { answers: Answer[]; marking: Marking }) {
  const [mixed, setMixed] = useState(() => shuffle(answers));
  const [turn, setTurn] = useState(0);
  const [onlyWrong, setOnlyWrong] = useState(false);
  const [explained, setExplained] = useState<string | null>(null);
  const shown = samplesAt(mixed, turn, onlyWrong);
  const columns = columnsOf(answers);
  const meaning = columns.find((column) => column.name === explained);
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
      {answers.some((answer) => answer.first === null) && (
        <p className="small">This old run didn't save what else came first.</p>
      )}
      {marking.off && <p className="small">To mark a sample as odd, first turn the Engine on.</p>}
      {marking.problem && <p role="alert">The mark was not saved. {marking.problem}</p>}
      <table className="samples">
        <thead>
          <tr>
            {columns.map(({ name, means }) => (
              <th key={name} scope="col">
                <button
                  type="button"
                  className="explain"
                  title={means}
                  aria-expanded={explained === name}
                  onClick={() => setExplained(explained === name ? null : name)}
                >
                  {name} <i aria-hidden="true">?</i>
                </button>
              </th>
            ))}
          </tr>
          {meaning && (
            <tr className="meaning">
              <td colSpan={columns.length} aria-live="polite">
                <strong>{meaning.name}:</strong> {meaning.means}
              </td>
            </tr>
          )}
        </thead>
        <tbody>
          {shown.map((answer) => (
            <Sample
              key={`${answer.asked} ${answer.correct}`}
              answer={answer}
              place={answers.indexOf(answer)}
              marking={marking}
            />
          ))}
          {shown.length === 0 && (
            <tr>
              <td colSpan={columns.length}>There are no wrong answers in this run.</td>
            </tr>
          )}
        </tbody>
      </table>
    </section>
  );
}

function Sample(props: { answer: Answer; place: number; marking: Marking }) {
  const { answer, place, marking } = props;
  const odd = marking.odd.includes(place);
  const saving = marking.sent.some((mark) => mark.answer === place);
  return (
    <tr className={answer.mark.replaceAll(" ", "-")}>
      <td className="asked">
        <strong>
          <bdi>{answer.asked}</bdi>
        </strong>
        <span className="small">
          {answer.kept ? "hidden" : "correct"}: <bdi>{answer.correct}</bdi>
        </span>
      </td>
      <td>
        <div className="first">
          {chipsOf(answer).map(({ place, word, correct }) => (
            <span key={word} className={correct ? "correct" : undefined}>
              {place}. <bdi>{word}</bdi>
            </span>
          ))}
        </div>
      </td>
      <td className="mark">
        {answer.mark}
        {!answer.counts && answer.mark !== "not enough text" && (
          <span className="small">
            {answer.part === "easy" ? "easy idea, counted apart" : "extra word, doesn't count"}
          </span>
        )}
      </td>
      <td>
        <button
          type="button"
          className="odd"
          aria-pressed={odd}
          disabled={marking.off || saving}
          onClick={() => marking.mark(place, !odd)}
        >
          {saving ? "Saving…" : odd ? "Marked as odd" : "Looks odd"}
        </button>
      </td>
    </tr>
  );
}

function smallPrint({ seconds, attributes, code, wordLists }: Details): string {
  const words = attributes.words_in_the_texts;
  const size = (count: number | null) =>
    count === null ? "an unknown number of" : count.toLocaleString("en-GB");
  const took = seconds === null ? "" : `It took ${seconds} seconds. `;
  return `${took}The texts had ${size(words.en)} English and ${size(words.fa)} Persian words. Code ${code}, word lists ${wordLists}.`;
}
