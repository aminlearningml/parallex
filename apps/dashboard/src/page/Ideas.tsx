import { useRef, useState } from "react";
import type { Idea, IdeasFile, IdeasFound, Reader } from "../shared/ideas.ts";
import { Rich } from "./bars.tsx";
import { capital, stepsOf } from "./idea-steps.tsx";
import { useLatest } from "./latest.ts";
import { Walk } from "./Walk.tsx";

/** Part 2 of "How it works": how far did each idea come, and why did it stop there? */
export function Ideas() {
  const { found, lost } = useLatest<IdeasFound>("/api/ideas", 10_000);
  return (
    <>
      <h1>What does it say about an idea?</h1>
      <p className="about-how">
        In part 1, we knew the right answer. For an idea such as <b>fear</b>, nobody knows it. Here
        you see how far each idea came, and why it stopped there.
      </p>
      {lost && (
        <p className="problem" role="alert">
          The dashboard's server doesn't answer. Start it again, and this page continues by itself.
        </p>
      )}
      {found && <IdeasExplained found={found} />}
    </>
  );
}

export function IdeasExplained({ found: { ideas, problem } }: { found: IdeasFound }) {
  if (problem) return <p className="problem">{problem}</p>;
  if (!ideas) return <p className="card">The file with the ideas is missing: data/ideas.json.</p>;
  return <Follow file={ideas} />;
}

function Follow({ file }: { file: IdeasFile }) {
  const { ideas, reader, news } = file;
  const [name, setName] = useState(ideas[0]?.name);
  const [chosen, setAt] = useState<number | null>(null);
  const steps = useRef<HTMLHeadingElement>(null);
  const changes = useRef<HTMLHeadingElement>(null);
  const idea = ideas.find((each) => each.name === name) ?? ideas[0];
  if (!idea) return null;
  const at = chosen ?? idea.stop - 1;
  const follow = (to: string, step: number | null) => {
    setName(to);
    setAt(step);
    if (step !== null) steps.current?.scrollIntoView({ block: "start" });
  };
  return (
    <>
      <p>
        <button
          type="button"
          className="plain"
          onClick={() => changes.current?.scrollIntoView({ block: "start" })}
        >
          What changed since {file.since}? ({news.length})
        </button>
      </p>
      <h2>{ideas.length} ideas, and where they are now</h2>
      <p className="quiet">Press an idea to follow it through the six steps below.</p>
      {/* biome-ignore lint/a11y/useSemanticElements: a fieldset can't be a grid everywhere */}
      <div className="board" role="group" aria-label="Choose an idea">
        {ideas.map((each) => (
          <button
            type="button"
            key={each.name}
            aria-pressed={each === idea}
            onClick={() => follow(each.name, null)}
          >
            <b>{capital(each.name)}</b>
            <Way idea={each} reader={reader} />
            <span>{each.result}</span>
          </button>
        ))}
        <p className="small">
          <span>✓ done</span> <span>■ stops here</span> <span>… waits</span>
        </p>
      </div>
      <h2 ref={steps}>Follow “{idea.name}”</h2>
      <Walk steps={stepsOf({ file, idea, follow })} at={at} onStep={setAt} />
      <h2 ref={changes}>What changed in the Engine since {file.since}?</h2>
      <p className="quiet">Newest first. Each one shows you the step that changed.</p>
      <ul className="news">
        {news.map((each) => (
          <li key={each.title} className="card">
            <small className="small">{each.date}</small>
            <b>{each.title}</b>
            <span>
              <Rich>{each.text}</Rich>
            </span>
            <button
              type="button"
              className="plain"
              onClick={() => follow(each.idea, each.step - 1)}
            >
              Show me with “{each.idea}”
            </button>
          </li>
        ))}
      </ul>
      <footer className="how-foot">
        <div>
          <h3>May we tell this to others?</h3>
          <p>
            <Rich>{file.tell}</Rich>
          </p>
        </div>
        <div>
          <h3>Where do the numbers come from?</h3>
          <p>
            <Rich>{file.source}</Rich>
          </p>
        </div>
      </footer>
    </>
  );
}

/** Does this idea wait in step 5 for the AI reader? */
export const waits = (idea: Idea, reader: Reader) => idea.stop === 5 && reader.state !== "stopped";

/** The six steps as small boxes. The words next to it say the same. */
function Way({ idea, reader }: { idea: Idea; reader: Reader }) {
  const end = waits(idea, reader) ? <i className="waits">…</i> : <i className="stops">■</i>;
  return (
    <span className="way" aria-hidden="true">
      {[1, 2, 3, 4, 5, 6].map((step) => (
        <span key={step}>
          {step < idea.stop ? <i className="done">✓</i> : step === idea.stop ? end : <i />}
        </span>
      ))}
    </span>
  );
}
