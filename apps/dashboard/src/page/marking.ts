import { useCallback, useEffect, useState } from "react";
import type { Engine } from "../shared/engine.ts";
import type { Marking } from "./Answer.tsx";
import { ask, type Marks, settle } from "./ask.ts";

/** The marks of one run. `saved` tells it which marks the files hold. */
export function useMarking(run: string | null, engine: Engine) {
  const [marks, setMarks] = useState<Marks>({ odd: [], sent: [], problem: null });
  useEffect(() => setMarks((before) => settle(before, engine.answered)), [engine.answered]);

  const saved = useCallback((odd: number[]) => setMarks((now) => ({ ...now, odd })), []);
  const mark = async (answer: number, odd: boolean) => {
    if (run === null) return;
    try {
      const request = await ask({ kind: "mark", run, answer, odd });
      setMarks((now) => ({ ...now, sent: [...now.sent, { request, answer, odd }], problem: null }));
    } catch (error) {
      setMarks((now) => ({ ...now, problem: (error as Error).message }));
    }
  };
  const off = engine.state === "off" || engine.state === "missing";
  const marking: Marking = { ...marks, off, mark };
  return { marking, saved };
}
