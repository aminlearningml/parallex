import { type ReactNode, useEffect, useState } from "react";
import type { ModelAnswer, ModelDetails } from "../shared/reader.ts";
import { Dialog } from "./Dialog.tsx";
import { dayOf, percent, timeOf } from "./graph.ts";
import { inWords } from "./Models.tsx";
import { samplesAt, shuffle } from "./samples.ts";

export function ModelPopup({ id, close }: { id: string; close: () => void }) {
  const [test, setTest] = useState<ModelDetails | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  useEffect(() => {
    const stop = new AbortController();
    fetch(`/api/models/${encodeURIComponent(id)}`, { signal: stop.signal })
      .then(async (answer) => {
        const found = await answer.json();
        if (answer.ok) setTest(found);
        else setProblem(found.problem);
      })
      .catch(() => {
        if (!stop.signal.aborted) setProblem("The dashboard's server doesn't answer.");
      });
    return () => stop.abort();
  }, [id]);
  return (
    <Dialog
      title={test?.model.name ?? "One moment"}
      above={test ? `${dayOf(test.updated)}, ${timeOf(test.updated)}` : undefined}
      close={close}
    >
      {problem && <p role="alert">{problem}</p>}
      {test && <AboutModel test={test} />}
    </Dialog>
  );
}

/** The same six questions as for a run, and then random samples. */
export function AboutModel({ test }: { test: ModelDetails }) {
  const { model, needed, right, found, answers, done, total, seconds, result } = test;
  const silent = answers.filter((answer) => answer.mark === "no answer").length;
  return (
    <>
      <dl className="six">
        <dt>What for?</dt>
        <dd>To see if this free model can read Persian well enough to help us check a gap.</dd>
        <dt>What was tested?</dt>
        <dd>
          {total} Persian sentences that linguists labeled. {test.done < total && `${done} so far.`}
        </dd>
        <dt>How?</dt>
        <dd>
          The model gets a sentence with a noun and a verb. Do they form one verb here, as in{" "}
          <bdi>صبر کردن</bdi>? It says yes or no. How we ask: {test.way}.
        </dd>
      </dl>
      <section className="outcome">
        <dl className="numbers">
          <Reached name="It says yes: is that right?" need={needed.right} enough={right.enough}>
            {inWords(right)}
          </Reached>
          <Reached name="Real verbs it found" need={needed.found} enough={found.enough}>
            {inWords(found)}
          </Reached>
        </dl>
        <p>
          {result === "reached" &&
            "It reached both limits. This is practice, so it is no pass yet."}
          {result === "not reached" && "It needs both limits, so it is not good enough yet."}
          {result === "not finished" && "It is not finished, so these numbers can still change."}
          {silent > 0 && ` ${silent} without an answer.`}
        </p>
      </section>
      <ModelSamples answers={answers} />
      <p className="small">
        {model.maker && `Made by ${model.maker}. `}
        {model.gigabytes && `The download is ${model.gigabytes} GB. `}
        {seconds !== null && `It took ${seconds} seconds for each sentence. `}
        Sentences: UD Persian PerDT, CC BY-SA 4.0.
      </p>
    </>
  );
}

type ReachedShown = { name: string; need: number; enough: boolean; children: ReactNode };

function Reached({ name, need, enough, children }: ReachedShown) {
  return (
    <div className={enough ? "right" : "wrong"}>
      <dt>{name}</dt>
      <dd className="happened">{children}</dd>
      <dt>We need {percent(need)}</dt>
    </div>
  );
}

const COLUMNS = [
  { name: "Sentence", means: "A real sentence. The noun and the verb we ask about are marked." },
  {
    name: "Linguists",
    means:
      "What linguists say: do the two marked words form one verb here? We take this as correct.",
  },
  { name: "Model", means: "What the model said. If it gave a reason, it is under the sentence." },
  {
    name: "Result",
    means:
      '"No answer" means that it was still thinking when its time was over. We count that as not found.',
  },
];

function ModelSamples({ answers }: { answers: ModelAnswer[] }) {
  const [mixed, setMixed] = useState(() => shuffle(answers));
  const [turn, setTurn] = useState(0);
  const [onlyWrong, setOnlyWrong] = useState(false);
  const shown = samplesAt(mixed, turn, onlyWrong);
  return (
    <section>
      <div className="choose">
        <h3>Random samples</h3>
        <label>
          <input
            type="checkbox"
            checked={onlyWrong}
            onChange={(event) => {
              setOnlyWrong(event.target.checked);
              setMixed(shuffle(answers));
              setTurn(0);
            }}
          />
          only wrong ones
        </label>
        <button type="button" className="plain" onClick={() => setTurn(turn + 1)}>
          Show others
        </button>
      </div>
      <table className="samples sentences">
        <thead>
          <tr>
            {COLUMNS.map(({ name, means }) => (
              <th key={name} scope="col">
                <button type="button" className="explain" aria-describedby={`about-${name}`}>
                  {name} <i aria-hidden="true">?</i>
                </button>
                <span role="tooltip" id={`about-${name}`}>
                  {means}
                </span>
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {shown.map((answer) => (
            <tr key={answers.indexOf(answer)} className={answer.mark.replace(" ", "-")}>
              <td>
                <p dir="rtl" lang="fa">
                  {marked(answer).map(({ text, asked, start }) =>
                    asked ? <mark key={start}>{text}</mark> : text,
                  )}
                </p>
                {answer.why && <p className="small">{answer.why}</p>}
              </td>
              <td>{answer.correct}</td>
              <td>{answer.said ?? "nothing"}</td>
              <td className="mark">{answer.mark}</td>
            </tr>
          ))}
          {shown.length === 0 && (
            <tr>
              <td colSpan={COLUMNS.length}>There is nothing to show yet.</td>
            </tr>
          )}
        </tbody>
      </table>
    </section>
  );
}

type Piece = { text: string; asked: boolean; start: number };

/** Cuts the sentence, so we can mark the two words. A word inside another word doesn't count. */
export function marked({ text, noun, verb }: ModelAnswer): Piece[] {
  const pieces: Piece[] = [];
  let start = 0;
  // The spaces stay in the list, so nothing of the sentence gets lost.
  for (const part of text.split(/(\s+)/)) {
    const bare = part.replace(/^[«(["]+|[.،؛:!؟?»)\]"]+$/g, "");
    pieces.push({ text: part, asked: part !== "" && (bare === noun || bare === verb), start });
    start += part.length;
  }
  return pieces;
}
