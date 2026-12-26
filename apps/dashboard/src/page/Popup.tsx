import { useEffect, useState } from "react";
import type { Engine } from "../shared/engine.ts";
import type { Answer, Details } from "../shared/run.ts";
import { Found, LooksOdd, type Marking } from "./Answer.tsx";
import { Dialog } from "./Dialog.tsx";
import { dayOf, nameOf, percent, shareOf, timeOf } from "./graph.ts";
import type { Group } from "./groups.ts";
import { useMarking } from "./marking.ts";
import {
  howWasItTested,
  inWords,
  whatFor,
  whatHappened,
  whatWasTested,
  whatWeExpected,
} from "./questions.ts";
import { columnsOf, samplesAt, shuffle } from "./samples.ts";

type Shown = {
  id: string;
  /** Every run behind the same dot. undefined: the page doesn't know this run yet. */
  group: Group | undefined;
  engine: Engine;
  open: (id: string) => void;
  close: () => void;
};

/** Opens over the graph. */
export function Popup({ id, group, engine, open, close }: Shown) {
  const run = group?.find((each) => each.id === id);
  return (
    <Dialog
      title={run ? nameOf(run) : "One moment"}
      above={run ? `${dayOf(run.date)}, ${timeOf(run.date)}` : undefined}
      close={close}
    >
      {group && group.length > 1 && <SameAnswers group={group} id={id} open={open} />}
      <Inside key={id} id={id} engine={engine} />
    </Dialog>
  );
}

/** The runs behind one dot. Each one had its own reason, so you can open each of them. */
export function SameAnswers(props: { group: Group; id: string; open: (id: string) => void }) {
  const { group, id, open } = props;
  return (
    <div className="same">
      <p>These {group.length} runs gave exactly the same answers:</p>
      <ul>
        {group.map((run) => (
          <li key={run.id}>
            <button
              type="button"
              className="sibling"
              aria-pressed={run.id === id}
              onClick={() => open(run.id)}
            >
              <strong>{timeOf(run.date)}</strong> {run.reason ?? "Nobody wrote down why."}
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}

function Inside({ id, engine }: { id: string; engine: Engine }) {
  const [run, setRun] = useState<Details | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const { marking, saved } = useMarking(id, engine);

  useEffect(() => {
    const stop = new AbortController();
    fetch(`/api/runs/${encodeURIComponent(id)}`, { signal: stop.signal })
      .then(async (answer) => {
        const found = await answer.json();
        if (!answer.ok) return setProblem(found.problem);
        setRun(found);
        saved(found.odd);
      })
      .catch(() => {
        if (!stop.signal.aborted) setProblem("The dashboard's server doesn't answer.");
      });
    return () => stop.abort();
  }, [id, saved]);

  if (problem) return <p role="alert">{problem}</p>;
  return run && <About run={run} marking={marking} />;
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
          {run.stopped
            ? "There is no result: you stopped this run."
            : "There is no result: the run is still going, or it broke halfway."}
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
  const shown = samplesAt(mixed, turn, onlyWrong);
  const columns = columnsOf(answers);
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
                  aria-describedby={`about ${name}`.replaceAll(" ", "-")}
                >
                  {name} <i aria-hidden="true">?</i>
                </button>
                <span role="tooltip" id={`about ${name}`.replaceAll(" ", "-")}>
                  {means}
                </span>
              </th>
            ))}
          </tr>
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
        <Found answer={answer} />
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
        <LooksOdd place={place} marking={marking} />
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
