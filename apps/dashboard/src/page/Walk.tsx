import { type ReactNode, useRef } from "react";

/** One step of the Engine, with the texts for the word or idea that you follow. */
export type Shown = {
  title: string;
  /** One line in the flowchart. */
  short: ReactNode;
  /** How that line looks. */
  look?: string;
  question: string;
  show: ReactNode;
  goesIn: ReactNode;
  comesOut: ReactNode;
  why: ReactNode;
  wrong: ReactNode;
  code: string;
};

type WalkShown = {
  steps: Shown[];
  at: number;
  onStep: (to: number) => void;
  /** Buttons after the last step. */
  end?: ReactNode;
};

/** A flowchart of steps. Press one to open it. */
export function Walk({ steps, at, onStep, end }: WalkShown) {
  const panel = useRef<HTMLElement>(null);
  const step = steps[at];
  if (!step) return null;
  const next = steps[at + 1];
  const go = (to: number, fromPanel: boolean) => {
    onStep(to);
    // On a phone, the opened step can be below what you see.
    const top = panel.current?.getBoundingClientRect().top ?? 0;
    if (fromPanel || top > window.innerHeight * 0.75) {
      panel.current?.scrollIntoView({ block: "start" });
    }
  };
  return (
    <>
      <ol className="flow">
        {steps.map(({ title, short, look }, n) => (
          <li key={title}>
            <button
              type="button"
              aria-current={n === at ? "step" : undefined}
              onClick={() => go(n, false)}
            >
              <b>
                {n + 1}. {title}
              </b>
              <small className={look}>{short}</small>
            </button>
          </li>
        ))}
      </ol>
      <section className="card step" ref={panel} aria-live="polite">
        <h2>{step.question}</h2>
        <div className="two">
          <div>{step.show}</div>
          <div className="reasons">
            <Reason title="What goes in">{step.goesIn}</Reason>
            <Reason title="What comes out">{step.comesOut}</Reason>
            <Reason title="Why do we do this?">{step.why}</Reason>
            <Reason title="What can go wrong?">{step.wrong}</Reason>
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
            end
          )}
        </div>
      </section>
    </>
  );
}

function Reason({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div>
      <h3>{title}</h3>
      <p>{children}</p>
    </div>
  );
}
