import { type FormEvent, useState } from "react";
import type { Answered, Engine, Running } from "../shared/engine.ts";
import { ask } from "./ask.ts";
import { Dialog } from "./Dialog.tsx";

export const START = "docker compose -f apps/engine/compose.yaml up --build wait";

export type Sending = { request: string; at: number };

const PATIENCE = 10_000; // After 10 seconds without an answer, you can ask again.

type Shown = {
  engine: Engine;
  /** The request that this page sent last, and when. */
  sent: Sending | null;
  start: () => void;
  open: (run: string) => void;
};

/** Is the Engine on, and what is it doing? */
export function EngineNow({ engine, sent, start, open }: Shown) {
  const { state, running, answered } = engine;
  const answer = answered.find((each) => each.request === sent?.request);
  const fresh = sent !== null && Date.now() - sent.at < PATIENCE;
  const asking = fresh && !answer && state === "waiting";
  return (
    <section className="card engine">
      <div className="now" aria-live="polite">
        <h2>
          <i className={`light ${state}`} />
          {state === "off" && "The Engine is off"}
          {state === "waiting" && (asking ? "Asking the Engine" : "The Engine is ready")}
          {state === "running" && "The Engine is doing a practice run"}
        </h2>
        {state === "off" && (
          <p>
            You can still look at every run. To start a new one, first turn the Engine on:{" "}
            <code>{START}</code>
          </p>
        )}
        {running && <p>What for? {running.reason}</p>}
        {answer && !running && <Ended answer={answer} open={open} />}
      </div>
      <button
        type="button"
        className="plain main"
        disabled={state !== "waiting" || asking}
        aria-haspopup="dialog"
        onClick={start}
      >
        New run
      </button>
      {running && <HowFar running={running} />}
    </section>
  );
}

function Ended({ answer, open }: { answer: Answered; open: (run: string) => void }) {
  const { status, why, run, step } = answer;
  if (status === "refused") return <p>It refused your request. {why}</p>;
  return (
    <p>
      {status === "done"
        ? "Your run is done."
        : `Your run broke${step ? ` at: ${step}` : ""}. ${why}`}{" "}
      {run && (
        <button type="button" className="link" onClick={() => open(run)}>
          See the run
        </button>
      )}
    </p>
  );
}

const STEPS = ["reading the counts", "comparing the words", "the other tests"];

function HowFar({ running }: { running: Running }) {
  const { step, word, done, total, right } = running;
  const at = step ? STEPS.indexOf(step) : -1;
  return (
    <ol className="steps">
      {STEPS.map((name, n) => (
        <li
          key={name}
          className={n < at ? "over" : n === at ? "here" : undefined}
          aria-current={n === at ? "step" : undefined}
        >
          <strong>{name}</strong>
          {n === at && done !== null && total !== null && (
            <>
              <progress value={done} max={total} aria-label="words compared" />
              <span className="small">
                {done} of {total}: <bdi>{word}</bdi>. {right} right so far
              </span>
            </>
          )}
        </li>
      ))}
    </ol>
  );
}

const LONGEST = 300; // The same as in contracts/request.schema.json.

/** The six questions, before the run. The Owner answers the first one. */
export function NewRun({ close, sent }: { close: () => void; sent: (request: string) => void }) {
  const [reason, setReason] = useState("");
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  const send = async (event: FormEvent) => {
    event.preventDefault();
    setBusy(true);
    try {
      sent(await ask({ kind: "practice", reason: reason.trim() }));
      close();
    } catch (error) {
      setProblem((error as Error).message);
      setBusy(false);
    }
  };
  return (
    <Dialog title="New practice run" close={close}>
      <form onSubmit={send}>
        <label className="reason">
          <strong>What is this run for?</strong>
          <input
            type="text"
            value={reason}
            maxLength={LONGEST}
            placeholder="One sentence, such as: to see if the new words work"
            onChange={(event) => setReason(event.target.value)}
          />
        </label>
        <dl className="six">
          <dt>What is tested?</dt>
          <dd>The word pairs that we know, such as dog and سگ.</dd>
          <dt>How?</dt>
          <dd>
            For each English word, the Engine ranks the Persian words by how alike they are used. It
            is right when the correct word is in the top 5.
          </dd>
          <dt>What do we expect?</dt>
          <dd>At least 80% right, and the other tests pass too.</dd>
        </dl>
        {problem && <p role="alert">{problem}</p>}
        <div className="choose">
          <p className="small">
            An exam opens only once, so you start it by typing the command, not here.
          </p>
          <button type="submit" className="plain main" disabled={busy || !reason.trim()}>
            Start
          </button>
        </div>
      </form>
    </Dialog>
  );
}
