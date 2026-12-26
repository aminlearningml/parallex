import { type FormEvent, useState } from "react";
import type { Answered, Ask, Engine, Running } from "../shared/engine.ts";
import { ask } from "./ask.ts";
import { Dialog } from "./Dialog.tsx";

export const START = "docker compose -f apps/dashboard/compose.yaml up --build";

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
          {state === "missing" && "The Engine doesn't answer"}
          {state === "off" && "The Engine is off"}
          {state === "waiting" && (asking ? "Asking the Engine" : "The Engine is ready")}
          {state === "running" && "The Engine is doing a practice run"}
        </h2>
        {state === "missing" && (
          <p>
            It starts together with this page, so wait a moment. Does it take longer? Stop the
            dashboard with Ctrl+C, and start it again: <code>{START}</code>
          </p>
        )}
        {state === "off" && (
          <p>You can still look at every run. To start a new one, first turn the Engine on.</p>
        )}
        {running && <p>What for? {running.reason}</p>}
        {answer && !running && <Ended answer={answer} open={open} />}
      </div>
      {state !== "missing" && (
        <div className="choices">
          {/* A new state has a new button, so an old press never counts for it. */}
          <Switch key={running?.request ?? state} engine={engine} />
          {!running && (
            <button
              type="button"
              className="plain main"
              disabled={state !== "waiting" || asking}
              aria-haspopup="dialog"
              onClick={start}
            >
              New run
            </button>
          )}
        </div>
      )}
      {running && <HowFar running={running} />}
    </section>
  );
}

/** Turns the Engine on or off. During a run, it stops the run. */
function Switch({ engine: { state, running, answered } }: { engine: Engine }) {
  const [pressed, setPressed] = useState<string | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const press = async (wish: Ask) => {
    setProblem(null);
    setPressed("");
    try {
      const request = await ask(wish);
      setPressed(request);
      // After a while without an answer, you can press again.
      setTimeout(() => setPressed((now) => (now === request ? null : now)), PATIENCE);
    } catch (error) {
      setProblem((error as Error).message);
      setPressed(null);
    }
  };
  const answer = answered.find((each) => each.request === pressed);
  const busy = pressed !== null && !answer;
  const [name, wish]: [string, Ask] = running
    ? [busy ? "Stopping" : "Stop this run", { kind: "stop", request: running.request }]
    : state === "off"
      ? [busy ? "Turning on" : "Turn on", { kind: "on" }]
      : [busy ? "Turning off" : "Turn off", { kind: "off" }];
  const why = problem ?? (answer?.status === "refused" ? answer.why : null);
  return (
    <>
      {why && <p role="alert">{why}</p>}
      <button type="button" className="plain" disabled={busy} onClick={() => press(wish)}>
        {name}
      </button>
    </>
  );
}

function Ended({ answer, open }: { answer: Answered; open: (run: string) => void }) {
  const { status, why, run, step } = answer;
  if (status === "refused") return <p>It refused your request. {why}</p>;
  return (
    <p>
      {status === "done"
        ? "Your run is done."
        : status === "stopped"
          ? "You stopped the run, so it has no result."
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
