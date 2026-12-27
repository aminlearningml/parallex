// Reads the runs that the Engine saved. It never writes, and it never marks an answer again.

import { readdir, readFile } from "node:fs/promises";
import { join } from "node:path";
import { Ajv2020, type ValidateFunction } from "ajv/dist/2020.js";
import type { Answered, Running } from "../shared/engine.ts";
import type { Notes } from "../shared/followed.ts";
import type { IdeasFile } from "../shared/ideas.ts";
import type {
  Answer,
  Attributes,
  Details,
  Kind,
  Problem,
  Run,
  Runs,
  Score,
  Test,
} from "../shared/run.ts";
import type { FollowedFile } from "./followed.ts";
import type { ReadersFile } from "./readers.ts";
import { sameAnswers } from "./wrong.ts";

type RunFile = {
  kind: Kind;
  date: string;
  exam?: number;
  reason: { text: string | null; added_later: boolean };
  attributes: Attributes;
  code: string;
  "word lists": string;
  result: object | null;
  step?: string;
  stopped?: string;
  seconds?: number;
};

type AnswersFile = Score & { tests: Test[]; answers: Answer[] };

type MarksFile = { marks: { answer: number }[] };
type ProgressFile = {
  state: "off" | "waiting" | "running";
  seen: string;
  running: Running | null;
  answered: Answered[];
};

export type Formats = {
  run: ValidateFunction<RunFile>;
  answers: ValidateFunction<AnswersFile>;
  marks: ValidateFunction<MarksFile>;
  progress: ValidateFunction<ProgressFile>;
  readers: ValidateFunction<ReadersFile>;
  followed: ValidateFunction<FollowedFile>;
  notes: ValidateFunction<Notes>;
  ideas: ValidateFunction<IdeasFile>;
  request: ValidateFunction<object>;
};

/** The formats of the files, from contracts/. */
export async function readFormats(contracts: string): Promise<Formats> {
  // "strict" would refuse a type that is a list, such as "a number or null".
  const ajv = new Ajv2020({ allowUnionTypes: true });
  const read = async (name: string) => readJson(join(contracts, `${name}.schema.json`));
  return {
    run: ajv.compile<RunFile>((await read("run")) as object),
    answers: ajv.compile<AnswersFile>((await read("answers")) as object),
    marks: ajv.compile<MarksFile>((await read("marks")) as object),
    progress: ajv.compile<ProgressFile>((await read("progress")) as object),
    readers: ajv.compile<ReadersFile>((await read("readers")) as object),
    followed: ajv.compile<FollowedFile>((await read("followed")) as object),
    notes: ajv.compile<Notes>((await read("word-notes")) as object),
    ideas: ajv.compile<IdeasFile>((await read("ideas")) as object),
    request: ajv.compile<object>((await read("request")) as object),
  };
}

/** Every run, from old to new. One bad file never hides the other runs. */
export async function readRuns(data: string, formats: Formats): Promise<Runs> {
  const { runs, problems } = await readEvery(data, formats);
  return {
    runs: runs.map((run, n) => forGraph({ ...run, repeats: repeats(runs[n - 1], run) })),
    problems,
  };
}

function repeats(before: Details | undefined, run: Details): boolean {
  const isResult = ({ kind, score }: Details) => kind === "practice" && score !== null;
  return before !== undefined && isResult(before) && isResult(run) && sameAnswers(before, run);
}

/** The same runs, with all their answers. */
export async function readEvery(
  data: string,
  formats: Formats,
): Promise<{ runs: Details[]; problems: Problem[] }> {
  const runs: Details[] = [];
  const problems: Problem[] = [];
  for (const id of await folders(join(data, "runs"))) {
    try {
      runs.push(await readRun(join(data, "runs", id), id, formats));
    } catch (error) {
      if (!(error instanceof FileProblem)) throw error;
      problems.push({ file: `runs/${id}/${error.file}`, problem: error.message });
    }
  }
  runs.sort((a, b) => Date.parse(a.date) - Date.parse(b.date));
  return { runs, problems };
}

/** One run with all its answers. null: there is no such run. */
export async function readDetails(
  data: string,
  id: string,
  formats: Formats,
): Promise<Details | Problem | null> {
  // The id comes from outside. So we only accept the name of a folder that is really there.
  if (!(await folders(join(data, "runs"))).includes(id)) return null;
  try {
    return await readRun(join(data, "runs", id), id, formats);
  } catch (error) {
    if (!(error instanceof FileProblem)) throw error;
    return { file: `runs/${id}/${error.file}`, problem: error.message };
  }
}

async function readRun(folder: string, id: string, formats: Formats): Promise<Details> {
  const run = await readChecked(folder, "run.json", formats.run);
  const found =
    run.result === null ? null : await readChecked(folder, "answers.json", formats.answers);
  return {
    id,
    kind: run.kind,
    exam: run.exam ?? null,
    date: run.date,
    reason: run.reason.text,
    score: found && pick(found),
    step: run.step ?? null,
    stopped: run.stopped !== undefined,
    tooLittle: found?.answers.filter((answer) => answer.mark === "not enough text").length ?? 0,
    repeats: false, // One run alone can't know it. readRuns does.
    attributes: run.attributes,
    code: run.code,
    wordLists: run["word lists"],
    addedLater: run.reason.added_later,
    seconds: run.seconds ?? null,
    tests: found?.tests ?? [],
    answers: found?.answers ?? [],
    odd: await readOdd(folder, formats),
  };
}

async function readOdd(folder: string, formats: Formats): Promise<number[]> {
  try {
    const { marks } = await readChecked(folder, "marks.json", formats.marks);
    return marks.map((mark) => mark.answer);
  } catch (error) {
    if (error instanceof FileProblem && error.missing) return []; // Nothing was marked.
    throw error;
  }
}

function pick({ result, right, counted, expected }: Score): Score {
  return { result, right, counted, expected };
}

/** Everything but the pop-up's part. The page asks for it every few seconds, so we keep it small. */
function forGraph({ addedLater, seconds, tests, answers, odd, ...run }: Details): Run {
  return run;
}

export class FileProblem extends Error {
  file: string;
  missing: boolean;
  constructor(file: string, message: string, missing = false) {
    super(message);
    this.file = file;
    this.missing = missing;
  }
}

const OLD_RUN = "This is an old run. Prepare it once with: parallex history";

export async function readChecked<T>(
  folder: string,
  file: string,
  follows: ValidateFunction<T>,
): Promise<T> {
  let content: unknown;
  try {
    content = await readJson(join(folder, file));
  } catch (error) {
    if (isMissing(error)) {
      throw new FileProblem(
        file,
        file === "answers.json" ? OLD_RUN : "The file is not there.",
        true,
      );
    }
    if (error instanceof SyntaxError) throw new FileProblem(file, "This is not a JSON file.");
    throw error;
  }
  if (follows(content)) return content;
  // Before RFC-007, the Engine didn't save a reason.
  if (file === "run.json" && !("reason" in Object(content))) throw new FileProblem(file, OLD_RUN);
  const [first] = follows.errors ?? [];
  throw new FileProblem(
    file,
    `Wrong format: ${first?.instancePath || "the file"} ${first?.message}`,
  );
}

async function readJson(file: string): Promise<unknown> {
  return JSON.parse(await readFile(file, "utf-8"));
}

async function folders(parent: string): Promise<string[]> {
  try {
    const found = await readdir(parent, { withFileTypes: true });
    return found.filter((entry) => entry.isDirectory()).map((entry) => entry.name);
  } catch (error) {
    if (isMissing(error)) return []; // Nobody has made a run yet.
    throw error;
  }
}

function isMissing(error: unknown): boolean {
  return error instanceof Error && "code" in error && error.code === "ENOENT";
}
