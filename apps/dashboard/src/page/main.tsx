import { StrictMode, useEffect } from "react";
import { createRoot } from "react-dom/client";
import type { Engine } from "../shared/engine.ts";
import type { Runs } from "../shared/run.ts";
import { useLatest } from "./latest.ts";
import { Page } from "./Page.tsx";
import "./style.css";

function App() {
  const engine = useLatest<Engine>("/api/engine", 500);
  const runs = useLatest<Runs>("/api/runs", 3000); // For runs that somebody typed.
  // When the Engine is done with something, the new dot should be there at once.
  const last = engine.found?.answered[0]?.request;
  // biome-ignore lint/correctness/useExhaustiveDependencies: `last` is the reason to look again
  useEffect(() => {
    runs.look();
  }, [last, runs.look]);
  return <Page found={runs.found} engine={engine.found} lost={runs.lost || engine.lost} />;
}

const root = document.getElementById("root");
if (root) {
  createRoot(root).render(
    <StrictMode>
      <App />
    </StrictMode>,
  );
}
