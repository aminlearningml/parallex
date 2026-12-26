// A data folder with made-up runs, from the examples in contracts/.

import { mkdir, mkdtemp, readFile, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import type { Answer, Details, Run } from "../src/shared/run.ts";

export const CONTRACTS = process.env.PARALLEX_CONTRACTS ?? "../../contracts";

export async function example(name: string) {
  return JSON.parse(await readFile(join(CONTRACTS, "examples", `${name}.json`), "utf-8"));
}

/** Writes the files of each run, and returns the data folder. A text is written as it is. */
export async function makeData(
  runs: Record<string, Record<string, object | string>>,
): Promise<string> {
  const data = await mkdtemp(join(tmpdir(), "dashboard-"));
  for (const [id, files] of Object.entries(runs)) {
    await mkdir(join(data, "runs", id), { recursive: true });
    for (const [name, content] of Object.entries(files)) {
      const text = typeof content === "string" ? content : JSON.stringify(content);
      await writeFile(join(data, "runs", id, name), text);
    }
  }
  return data;
}

export function makeRun(more: Partial<Run> = {}): Run {
  return {
    id: "a-run",
    kind: "practice",
    exam: null,
    date: "2026-01-02T03:04:05+00:00",
    reason: "to try it",
    score: { result: "passed", right: 9, counted: 10, expected: { share: 0.8, right: null } },
    step: null,
    stopped: false,
    tooLittle: 0,
    repeats: false,
    attributes: {
      word_forms: "counted",
      origin: { en: "native", fa: "native" },
      words_in_the_texts: { en: 1000, fa: 1000 },
      several_words: "a way",
    },
    code: "a",
    wordLists: "b",
    ...more,
  };
}

export function makeAnswer(more: Partial<Answer> = {}): Answer {
  return {
    part: "practice",
    asked: "ask",
    kept: null,
    correct: "good",
    place: 2,
    choices: 20,
    needed_place: 5,
    first: ["other", "good", "third"],
    mark: "right",
    counts: true,
    ...more,
  };
}

export function makeDetails(more: Partial<Details> = {}): Details {
  return {
    ...makeRun(),
    addedLater: false,
    seconds: 1.5,
    tests: [],
    answers: [makeAnswer()],
    odd: [],
    ...more,
  };
}
