// What the page can ask the Engine, and what the Engine says about itself.
// The names are the same as in contracts/request.schema.json and contracts/progress.schema.json.

/** The server adds the format and the time. */
export type Ask =
  | { kind: "practice"; reason: string }
  | { kind: "mark"; run: string; answer: number; odd: boolean }
  | { kind: "on" }
  | { kind: "off" }
  /** `request`: the one that started the run. */
  | { kind: "stop"; request: string };

export type Running = {
  request: string;
  reason: string;
  /** The name of its folder in data/runs. */
  run: string | null;
  step: string | null;
  word: string | null;
  done: number | null;
  total: number | null;
  right: number | null;
};

export type Answered = {
  request: string;
  status: "done" | "refused" | "broke" | "stopped";
  why: string | null;
  run: string | null;
  step: string | null;
};

export type Engine = {
  /** missing: it gives no sign of life. off: it is there, but it starts nothing. */
  state: "missing" | "off" | "waiting" | "running";
  running: Running | null;
  /** The last requests, the newest first. */
  answered: Answered[];
};
