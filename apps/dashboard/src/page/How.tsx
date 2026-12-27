import { useState } from "react";
import type { Followed, FollowedRun, Notes, Word } from "../shared/followed.ts";
import { Fa } from "./bars.tsx";
import { dayOf, timeOf } from "./graph.ts";
import { Ideas } from "./Ideas.tsx";
import { useLatest } from "./latest.ts";
import { isRight, type Seen, STEPS } from "./steps.tsx";
import { show } from "./view.ts";
import { Walk } from "./Walk.tsx";
import "./how.css";

type Part = "how" | "ideas";

/** Opens a part from its top. */
function open(part: Part): void {
  show(part);
  window.scrollTo(0, 0);
}

/** The third view. Part 1 follows a known word through the Engine, and part 2 an idea. */
export function How({ part }: { part: Part }) {
  return (
    <>
      {/* biome-ignore lint/a11y/useSemanticElements: a fieldset can't stand in one line */}
      <div className="pick parts-of-how" role="group" aria-label="Part">
        <button type="button" aria-pressed={part === "how"} onClick={() => open("how")}>
          1. Does it find known words?
        </button>
        <button type="button" aria-pressed={part === "ideas"} onClick={() => open("ideas")}>
          2. What does it say about an idea?
        </button>
      </div>
      {part === "how" ? <KnownWords /> : <Ideas />}
    </>
  );
}

function KnownWords() {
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
  const place = run.words.findIndex((each) => each.asked === asked);
  const word = run.words[place] ?? run.words[0];
  if (!word) return null;

  const seen: Seen = { run, word, notes, note: noteOf(word, run, notes), chosen, choose };
  const other = run.words[(Math.max(place, 0) + 1) % run.words.length];
  const follow = (to: Word) => {
    setAsked(to.asked);
    choose(null);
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
      <Walk
        steps={STEPS.map((step, n) => ({
          title: step.title,
          short: step.short(seen),
          look: endOf(n, seen),
          question: step.question,
          show: step.show(seen),
          goesIn: step.goesIn(seen),
          comesOut: step.comesOut(seen),
          why: step.why(seen),
          wrong: step.wrong(seen),
          code: step.code,
        }))}
        at={at}
        onStep={setAt}
        end={
          <span className="last">
            {other && other !== word && (
              <button
                type="button"
                className="plain"
                onClick={() => {
                  follow(other);
                  setAt(0);
                }}
              >
                Now follow “{other.asked}”
              </button>
            )}
            <button type="button" className="plain main" onClick={() => open("ideas")}>
              Now follow a real idea
            </button>
          </span>
        }
      />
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
