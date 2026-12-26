import { useState } from "react";
import type { Runs } from "../shared/run.ts";
import { Different } from "./Different.tsx";
import type { Attribute } from "./different.ts";
import { Graph } from "./Graph.tsx";
import { Popup } from "./Popup.tsx";

/** `found` is null until the first answer of the server. */
export function Page({ found, lost }: { found: Runs | null; lost: boolean }) {
  const [open, setOpen] = useState<string | null>(null);
  const [chosen, setChosen] = useState<Attribute | null>(null);
  return (
    <main>
      <h1>What did we expect, and what happened?</h1>
      <p className="quiet">
        Every practice run and exam of the Parallex Engine, from old to new. Press one to see more.
      </p>
      {lost && (
        <p className="problem" role="alert">
          The dashboard's server doesn't answer. Start it again, and this page continues by itself.
        </p>
      )}
      {found && (
        <>
          <section className="card">
            {found.runs.length ? (
              <>
                <Legend />
                <Graph
                  runs={found.runs}
                  open={setOpen}
                  chosen={chosen}
                  choose={(attribute) => setChosen(attribute === chosen ? null : attribute)}
                />
                <Different runs={found.runs} chosen={chosen} open={setOpen} />
              </>
            ) : (
              <p>
                There are no runs yet. Make one with: <code>parallex run --reason "why"</code>
              </p>
            )}
          </section>
          {found.problems.length > 0 && (
            <section className="problem">
              <h2>Runs we can't show</h2>
              <ul>
                {found.problems.map(({ file, problem }) => (
                  <li key={file}>
                    <code>{file}</code>: {problem}
                  </li>
                ))}
              </ul>
            </section>
          )}
        </>
      )}
      {open && <Popup key={open} id={open} close={() => setOpen(null)} />}
    </main>
  );
}

function Legend() {
  return (
    <div className="legend">
      <strong>Share of words the Engine got right</strong>
      <span className="passed">
        <i className="dot circle" />
        practice run
      </span>
      <span className="passed">
        <i className="dot diamond" />
        exam
      </span>
      <span>
        <i className="expected" />
        what we expected at least
      </span>
      <span className="failed">
        <i className="dot circle" />
        failed
      </span>
    </div>
  );
}
