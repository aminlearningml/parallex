import { type ReactNode, useRef, useState } from "react";
import type { Followed, FollowedRun, Notes, Word } from "../shared/followed.ts";
import { dayOf, timeOf } from "./graph.ts";
import { useLatest } from "./latest.ts";
import { Fa, isRight, type Seen, STEPS } from "./steps.tsx";
import "./how.css";

/** The third view: one word, followed through the six steps of the Engine. */
export function How() {
  const { found, lost } = useLatest<Followed>("/api/followed", 10_000);
  return (
    <>
      <h1>How the Engine works</h1>
      <p className="about-how">
        The Engine has no dictionary. It guesses what a word means from <b>the words around it</b>.
        Then it looks for the Persian word that is used in the same way. Follow one word through the
        six steps, and press a step to open it.
      </p>
      {lost && (
        <p className="problem" role="alert">
          The dashboard's server doesn't answer. Start it again, and this page continues by itself.
        </p>
      )}
      {found && <Explained found={found} />}
    </>
  );
}

export function Explained({ found: { followed, notes, problem } }: { found: Followed }) {
  if (problem) return <p className="problem">{problem}</p>;
  if (!followed) {
    return (
      <p className="card">
        This page follows real words from a practice run, and there is no run yet that saved them.
        Go to "Engine" and press "New run". When it is done, you see the steps here.
      </p>
    );
  }
  const { score, date, texts } = followed;
  return (
    <>
      <Flow run={followed} notes={notes} />
      <footer className="how-foot">
        <div>
          <h3>What is all this for?</h3>
          <p>
            We know that dog is <Fa>سگ</Fa>. So we can check if the Engine finds it. In this
            practice run it was right for {score.right} of {score.counted} words. Only an Engine
            that finds easy words can help with the real question: is an idea such as fear used
            differently in the two languages?
          </p>
        </div>
        <div>
          <h3>Where do the numbers come from?</h3>
          <p>
            From the practice run of {dayOf(date)}, {timeOf(date)}. The texts are from{" "}
            {nameOf(texts.en.version)} and {nameOf(texts.fa.version)} ({texts.en.license}). The
            example sentences in step 3 are made up. In steps 1 and 2, “about” means a rough number.
            The rest is counted.
          </p>
        </div>
      </footer>
    </>
  );
}

/** "HuggingFaceFW/fineweb@9bb2..." becomes "HuggingFaceFW/fineweb". */
const nameOf = (version: string) => version.split("@")[0];

type FlowShown = { run: NonNullable<Followed["followed"]>; notes: Notes | null };

function Flow({ run, notes }: FlowShown) {
  const [asked, setAsked] = useState(run.words[0]?.asked);
  const [at, setAt] = useState(0);
  const [chosen, choose] = useState<string | null>(null);
  const panel = useRef<HTMLElement>(null);
  const place = run.words.findIndex((each) => each.asked === asked);
  const word = run.words[place] ?? run.words[0];
  const step = STEPS[at];
  if (!word || !step) return null;

  const seen: Seen = { run, word, notes, note: noteOf(word, run, notes), chosen, choose };
  const next = STEPS[at + 1];
  const other = run.words[(Math.max(place, 0) + 1) % run.words.length];
  const follow = (to: Word) => {
    setAsked(to.asked);
    choose(null);
  };
  const go = (to: number, fromPanel: boolean) => {
    setAt(to);
    // On a phone, the opened step can be below what you see.
    const top = panel.current?.getBoundingClientRect().top ?? 0;
    if (fromPanel || top > window.innerHeight * 0.75) {
      panel.current?.scrollIntoView({ block: "start" });
    }
  };
  return (
    <>
      {/* biome-ignore lint/a11y/useSemanticElements: a fieldset can't stand in one line */}
      <div className="pick" role="group" aria-label="Choose a word">
        <span>Follow:</span>
        {run.words.map((each) => (
          <button
            type="button"
            key={each.asked}
            aria-pressed={each === word}
            onClick={() => follow(each)}
          >
            <b>{each.asked}</b>, it goes {isRight(each, run) ? "right" : "wrong"}
          </button>
        ))}
      </div>
      <ol className="flow">
        {STEPS.map(({ title, short }, n) => (
          <li key={title}>
            <button
              type="button"
              aria-current={n === at ? "step" : undefined}
              onClick={() => go(n, false)}
            >
              <b>
                {n + 1}. {title}
              </b>
              <small className={endOf(n, seen)}>{short(seen)}</small>
            </button>
          </li>
        ))}
      </ol>
      <section className="card step" ref={panel} aria-live="polite">
        <h2>{step.question}</h2>
        <div className="two">
          <div>{step.show(seen)}</div>
          <div className="reasons">
            <Reason title="What goes in">{step.goesIn(seen)}</Reason>
            <Reason title="What comes out">{step.comesOut(seen)}</Reason>
            <Reason title="Why do we do this?">{step.why(seen)}</Reason>
            <Reason title="What can go wrong?">{step.wrong(seen)}</Reason>
            <p className="small">
              In the code, this part is called <b>{step.code}</b>.
            </p>
          </div>
        </div>
        <div className="onward">
          {at > 0 && (
            <button type="button" className="plain" onClick={() => go(at - 1, true)}>
              Back
            </button>
          )}
          {next ? (
            <button type="button" className="plain main" onClick={() => go(at + 1, true)}>
              Next: {next.title.toLowerCase()}
            </button>
          ) : (
            other &&
            other !== word && (
              <button
                type="button"
                className="plain main"
                onClick={() => {
                  follow(other);
                  go(0, true);
                }}
              >
                Now follow “{other.asked}”
              </button>
            )
          )}
        </div>
      </section>
    </>
  );
}

function endOf(step: number, { word, run }: Seen): string | undefined {
  if (step < STEPS.length - 1) return undefined;
  return isRight(word, run) ? "end right" : "end wrong";
}

/** The notes about this word, but only while they are still true. */
export function noteOf(word: Word, run: FollowedRun, notes: Notes | null) {
  const note = notes?.words[word.asked];
  const first = word.compared[0]?.word;
  if (!note || note.when.first !== first) return null;
  return note.when.right === isRight(word, run) ? note : null;
}

function Reason({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div>
      <h3>{title}</h3>
      <p>{children}</p>
    </div>
  );
}
