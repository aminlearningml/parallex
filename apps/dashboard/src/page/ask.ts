import type { Answered, Ask } from "../shared/engine.ts";

/** Leaves a request for the Engine. Returns its name, or throws with the reason why not. */
export async function ask(wish: Ask): Promise<string> {
  const answer = await fetch("/api/requests", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(wish),
  }).catch(() => {
    throw new Error("The dashboard's server doesn't answer.");
  });
  const found = await answer.json();
  if (!answer.ok) throw new Error(found.problem);
  return found.request;
}

/** A mark that is on its way to the Engine. */
export type Sent = { request: string; answer: number; odd: boolean };
export type Marks = { odd: number[]; sent: Sent[]; problem: string | null };

/** Only when the Engine says "done" is a mark really saved. */
export function settle(marks: Marks, answered: Answered[]): Marks {
  let { odd, sent, problem } = marks;
  for (const mark of marks.sent) {
    const found = answered.find((each) => each.request === mark.request);
    if (!found) continue;
    sent = sent.filter((each) => each !== mark);
    if (found.status === "done") {
      odd = odd.filter((answer) => answer !== mark.answer);
      if (mark.odd) odd = [...odd, mark.answer];
    } else problem = found.why;
  }
  return sent === marks.sent ? marks : { odd, sent, problem };
}
