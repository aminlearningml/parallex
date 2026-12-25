import { StrictMode, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import type { Runs } from "../shared/run.ts";
import { Page } from "./Page.tsx";
import "./style.css";

const EVERY = 3000; // A new run appears by itself, within 3 seconds.

function App() {
  const [found, setFound] = useState<Runs | null>(null);
  const [lost, setLost] = useState(false);
  useEffect(() => {
    const look = async () => {
      try {
        const answer = await fetch("/api/runs");
        if (!answer.ok) throw new Error(answer.statusText);
        setFound(await answer.json());
        setLost(false);
      } catch {
        setLost(true);
      }
    };
    look();
    const timer = setInterval(look, EVERY);
    return () => clearInterval(timer);
  }, []);
  return <Page found={found} lost={lost} />;
}

const root = document.getElementById("root");
if (root) {
  createRoot(root).render(
    <StrictMode>
      <App />
    </StrictMode>,
  );
}
