// Reads the runs that the Engine saved. It never writes, and it never marks an answer again.

import { readdir, readFile } from "node:fs/promises";
import { join } from "node:path";
import { Ajv2020, type ValidateFunction } from "ajv/dist/2020.js";
import type { Kind, Problem, Run, Runs, Score } from "../shared/run.ts";

type RunFile = {
  kind: Kind;
  date: string;
  exam?: number;
  reason: { text: string | null };
  result: object | null;
};

export type Formats = { run: ValidateFunction<RunFile>; answers: ValidateFunction<Score> };

/** The formats of the files, from contracts/. */
export async function readFormats(contracts: string): Promise<Formats> {
  // "strict" would refuse a type that is a list, such as "a number or null".
  const ajv = new Ajv2020({ allowUnionTypes: true });
  const read = async (name: string) => readJson(join(contracts, `${name}.schema.json`));
  return {
    run: ajv.compile<RunFile>((await read("run")) as object),
    answers: ajv.compile<Score>((await read("answers")) as object),
  };
}

/** Every run, from old to new. One bad file never hides the other runs. */
export async function readRuns(data: string, formats: Formats): Promise<Runs> {
  const runs: Run[] = [];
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

async function readRun(folder: string, id: string, formats: Formats): Promise<Run> {
  const run = await readChecked(folder, "run.json", formats.run);
  const finished = run.result !== null;
  return {
    id,
    kind: run.kind,
    exam: run.exam ?? null,
    date: run.date,
    reason: run.reason.text,
    score: finished ? pick(await readChecked(folder, "answers.json", formats.answers)) : null,
  };
}

/** Only what the graph needs. The answers themselves stay here. */
function pick({ result, right, counted, expected }: Score): Score {
  return { result, right, counted, expected };
}

class FileProblem extends Error {
  file: string;
  constructor(file: string, message: string) {
    super(message);
    this.file = file;
  }
}

const OLD_RUN = "This is an old run. Prepare it once with: parallex history";

async function readChecked<T>(
  folder: string,
  file: string,
  follows: ValidateFunction<T>,
): Promise<T> {
  let content: unknown;
  try {
    content = await readJson(join(folder, file));
  } catch (error) {
    if (isMissing(error)) {
      throw new FileProblem(file, file === "answers.json" ? OLD_RUN : "The file is not there.");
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
