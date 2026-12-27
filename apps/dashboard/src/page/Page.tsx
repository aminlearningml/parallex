import { useState } from "react";
import type { Engine } from "../shared/engine.ts";
import type { Runs } from "../shared/run.ts";
import { Different } from "./Different.tsx";
import type { Attribute } from "./different.ts";
import { EngineNow, NewRun, type Sending } from "./Engine.tsx";
import { Graph } from "./Graph.tsx";
import { groupsOf } from "./groups.ts";
import { How } from "./How.tsx";
import { Models } from "./Models.tsx";
import { Popup } from "./Popup.tsx";
import { show, useView } from "./view.ts";
import { Wrong } from "./Wrong.tsx";

type Shown = { found: Runs | null; engine: Engine | null; lost: boolean };

/** `found` and `engine` are null until the first answer of the server. */
export function Page({ found, engine, lost }: Shown) {
  const view = useView();
  const [open, setOpen] = useState<string | null>(null);
  const [asking, setAsking] = useState(false);
  const [sent, setSent] = useState<Sending | null>(null);
  const [chosen, setChosen] = useState<Attribute | null>(null);
  return (
    <main>
      <nav className="views" aria-label="What do you want to see?">
        <button type="button" aria-pressed={view === "engine"} onClick={() => show("engine")}>
          Engine
        </button>
        <button type="button" aria-pressed={view === "models"} onClick={() => show("models")}>
          AI models
        </button>
        <button
          type="button"
          aria-pressed={view === "how" || view === "ideas"}
          onClick={() => show("how")}
        >
          How it works
        </button>
      </nav>
      {view === "models" && <Models engine={engine} />}
      {(view === "how" || view === "ideas") && <How part={view} />}
      {view === "engine" && (
        <>
          <h1>What did we expect, and what happened?</h1>
          <p className="quiet">
            Every practice run and exam of the Parallex Engine, from old to new. Runs in a row with
            exactly the same answers share one dot. Press a dot to see more.
          </p>
          {lost && (
            <p className="problem" role="alert">
              The dashboard's server doesn't answer. Start it again, and this page continues by
              itself.
            </p>
          )}
          {engine && !lost && (
            <EngineNow engine={engine} sent={sent} start={() => setAsking(true)} open={setOpen} />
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
                      now={engine?.running?.run ?? null}
                      chosen={chosen}
                      choose={(attribute) => setChosen(attribute === chosen ? null : attribute)}
                    />
                    <Different runs={found.runs} chosen={chosen} open={setOpen} />
                  </>
                ) : (
                  <p>There are no runs yet.</p>
                )}
              </section>
              {engine && <Wrong runs={found.runs} engine={engine} />}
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
          {asking && (
            <NewRun
              close={() => setAsking(false)}
              sent={(request) => setSent({ request, at: Date.now() })}
            />
          )}
          {open && engine && (
            <Popup
              id={open}
              groups={groupsOf(found?.runs ?? [])}
              engine={engine}
              open={setOpen}
              close={() => setOpen(null)}
            />
          )}
        </>
      )}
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
