import { StrictMode, useCallback, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import type { Engine } from "../shared/engine.ts";
import type { Runs } from "../shared/run.ts";
import { Page } from "./Page.tsx";
import "./style.css";

/** Asks the server again and again. `lost`: it doesn't answer. */
function useLatest<T>(address: string, every: number) {
  const [found, setFound] = useState<T | null>(null);
  const [lost, setLost] = useState(false);
  const look = useCallback(async () => {
    try {
      const answer = await fetch(address);
      if (!answer.ok) throw new Error(answer.statusText);
      setFound(await answer.json());
      setLost(false);
    } catch {
      setLost(true);
    }
  }, [address]);
  useEffect(() => {
    look();
    const timer = setInterval(look, every);
    return () => clearInterval(timer);
  }, [look, every]);
  return { found, lost, look };
}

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
