import { type ReactNode, useEffect, useRef, useState } from "react";
import type { Engine } from "../shared/engine.ts";
import type { Answer, Details, Run, Score } from "../shared/run.ts";
import { Chips, LooksOdd, type Marking } from "./Answer.tsx";
import { Dialog } from "./Dialog.tsx";
import { beforeOf } from "./different.ts";
import { dotOf } from "./Graph.tsx";
import { dayOf, nameOf, percent, shareOf, timeOf } from "./graph.ts";
import type { Group } from "./groups.ts";
import { useMarking } from "./marking.ts";
import {
  howWasItTested,
  inWords,
  notFoundInWords,
  whatHappened,
  whatNotFoundMeans,
  whatWasTested,
  whatWeExpected,
} from "./questions.ts";
import { Since } from "./Since.tsx";
import { AT_ONCE, chipsOf, columnsOf, nth, othersOf, samplesAt, shuffle } from "./samples.ts";

type Shown = {
  id: string;
  /** Every dot of the graph, from old to new. */
  groups: Group[];
  engine: Engine;
  open: (id: string) => void;
  close: () => void;
};

/** Opens over the graph. "Older" and "Newer" go to the dot next to this one. */
export function Popup({ id, groups, engine, open, close }: Shown) {
  const at = groups.findIndex((group) => group.some((run) => run.id === id));
  const group = groups[at]; // undefined: the page doesn't know this run yet.
  const run = group?.find((each) => each.id === id);
  const back = () => {
    close();
    if (group) document.getElementById(dotOf(group[0]))?.focus();
  };
  return (
    <Dialog
      title={run ? (run.reason ?? "No reason was saved") : "One moment"}
      above={run ? `${nameOf(run)}, ${dayOf(run.date)}, ${timeOf(run.date)}` : undefined}
      steps={
        <Steps
          older={groups[at - 1]?.[0]}
          newer={at < 0 ? undefined : groups[at + 1]?.[0]}
          open={open}
        />
      }
      close={back}
    >
      <Inside key={id} id={id} engine={engine}>
        {group && group.length > 1 && <SameAnswers group={group} id={id} open={open} />}
        {group?.[0].score && (
          <Since
            run={group[0]}
            before={beforeOf(
              groups.map(([first]) => first),
              group[0],
            )}
          />
        )}
      </Inside>
    </Dialog>
  );
}

type StepsShown = { older: Run | undefined; newer: Run | undefined; open: (id: string) => void };

export function Steps({ older, newer, open }: StepsShown) {
  const box = useRef<HTMLDivElement>(null);
  const pressed = useRef<HTMLButtonElement | null>(null);
  // At the end, the pressed button turns off. A button that is off loses the keyboard, so the other one gets it.
  useEffect(() => {
    if (pressed.current?.disabled) {
      box.current?.querySelector<HTMLButtonElement>("button:enabled")?.focus();
    }
    pressed.current = null;
  });
  const step = (name: string, to: Run | undefined) => (
    <button
      type="button"
      className="plain"
      disabled={!to}
      onClick={(event) => {
        pressed.current = event.currentTarget;
        if (to) open(to.id);
      }}
    >
      {name}
    </button>
  );
  return (
    <div className="steps-between" ref={box}>
      {step("Older", older)}
      {step("Newer", newer)}
    </div>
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
              <strong>{timeOf(run.date)}</strong> {run.reason ?? "No reason was saved"}
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}

type InsideShown = { id: string; engine: Engine; children: ReactNode };

function Inside({ id, engine, children }: InsideShown) {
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
  return (
    run && (
      <About run={run} marking={marking}>
        {children}
      </About>
    )
  );
}

type AboutShown = { run: Details; marking: Marking; children?: ReactNode };

/** The result first, and last how it was tested. `children` stand right under the result. */
export function About({ run, marking, children }: AboutShown) {
  const { score, stopped, step } = run;
  return (
    <>
      {score ? (
        <Outcome run={run} score={score} />
      ) : (
        <p className="outcome">
          {stopped
            ? "You stopped this run, so there is no result."
            : "There is no result: the run is still going, or it broke halfway."}
          {step && ` The last step it reached: ${step}.`}
        </p>
      )}
      {children}
      {score && <Answers run={run} marking={marking} />}
      <section>
        <h3>What was tested?</h3>
        <p>
          {whatWasTested(run)} {!score && howWasItTested(run)}
        </p>
        <p className="small">{smallPrint(run)}</p>
      </section>
    </>
  );
}

function Outcome({ run, score }: { run: Details; score: Score }) {
  const failed = run.tests.filter((test) => test.result !== "passed");
  return (
    <section className={`outcome ${score.result.replace(" ", "-")}`}>
      <p>
        <strong className="happened">{whatHappened(score)}</strong> {whatWeExpected(score)}
      </p>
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

/** Every word it did not find, and a few that it did by chance, because it can be right by luck. */
function Answers({ run, marking }: { run: Details; marking: Marking }) {
  const { answers } = run;
  const [right] = useState(() => shuffle(answers.filter(({ mark }) => mark === "right")));
  const [turn, setTurn] = useState(0);
  const wrong = answers.filter(({ mark }) => mark === "wrong");
  const tooLittle = answers.filter(({ mark }) => mark === "not enough text");
  return (
    <>
      <section>
        <h3>{notFoundInWords(wrong.length)}</h3>
        <p className="small">{whatNotFoundMeans(run, wrong.length)}</p>
        {answers.some((answer) => answer.first === null) && (
          <p className="small">This old run didn't save what else came first.</p>
        )}
        {marking.off && <p className="small">To mark a word as odd, first turn the Engine on.</p>}
        {marking.problem && <p role="alert">The mark was not saved. {marking.problem}</p>}
        <Samples mark="wrong" shown={wrong} answers={answers} marking={marking} />
      </section>
      {right.length > 0 && (
        <section>
          <div className="choose">
            <h3>Some words it did find</h3>
            {right.length > AT_ONCE && (
              <button type="button" className="plain" onClick={() => setTurn(turn + 1)}>
                Show others
              </button>
            )}
          </div>
          <Samples
            mark="right"
            shown={samplesAt(right, turn, false)}
            answers={answers}
            marking={marking}
          />
        </section>
      )}
      {tooLittle.length > 0 && (
        <section>
          <h3>Too little text</h3>
          <p>
            <bdi>{tooLittle.map(({ asked }) => asked).join(", ")}</bdi>
          </p>
        </section>
      )}
    </>
  );
}

type SamplesShown = {
  mark: "right" | "wrong";
  shown: Answer[];
  answers: Answer[];
  marking: Marking;
};

function Samples({ mark, shown, answers, marking }: SamplesShown) {
  if (shown.length === 0) return null;
  return (
    <table className="samples">
      <thead>
        <tr>
          {columnsOf(mark).map(({ name, means }) => {
            const about = `about ${mark} ${name}`.replaceAll(" ", "-");
            return (
              <th key={name} scope="col">
                <button type="button" className="explain" aria-describedby={about}>
                  {name} <i aria-hidden="true">?</i>
                </button>
                <span role="tooltip" id={about}>
                  {means}
                </span>
              </th>
            );
          })}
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
      </tbody>
    </table>
  );
}

function Sample(props: { answer: Answer; place: number; marking: Marking }) {
  const { answer, place, marking } = props;
  const wrong = answer.mark === "wrong";
  return (
    <tr className={answer.mark}>
      <td className="asks">
        <strong>
          <bdi>{answer.asked}</bdi>
        </strong>{" "}
        {wrong ? "should give" : "gives"}{" "}
        <strong>
          <bdi>{answer.correct}</bdi>
        </strong>
        <span className="small">It came {nth(answer.place)}</span>
        {!answer.counts && (
          <span className="small">
            {answer.part === "easy" ? "easy idea, counted apart" : "extra word, doesn't count"}
          </span>
        )}
      </td>
      <td>
        <Chips chips={wrong ? othersOf(answer) : chipsOf(answer)} />
      </td>
      <td>
        <LooksOdd place={place} marking={marking} />
      </td>
    </tr>
  );
}

function smallPrint({ seconds, attributes, code, wordLists, reason, addedLater }: Details): string {
  const words = attributes.words_in_the_texts;
  const size = (count: number | null) =>
    count === null ? "an unknown number of" : count.toLocaleString("en-GB");
  const took = seconds === null ? "" : `It took ${seconds} seconds. `;
  const later = reason && addedLater ? " The reason was added later, from our notes." : "";
  return `${took}The texts had ${size(words.en)} English and ${size(words.fa)} Persian words. Code ${code}, word lists ${wordLists}.${later}`;
}
