// The newest practice run that saved how it came to an answer. For the view "How it works".

import { join } from "node:path";
import type { Followed, FollowedRun } from "../shared/followed.ts";
import { FileProblem, type Formats, readChecked, readRuns } from "./runs.ts";

export type FollowedFile = FollowedRun & { format: 1 };

export async function readFollowed(data: string, formats: Formats): Promise<Followed> {
  const { runs } = await readRuns(data, formats);
  try {
    const notes = await readIfThere(data, "word-notes.json", formats.notes);
    for (const { id, kind, date, score } of runs.reverse()) {
      if (kind !== "practice" || !score) continue;
      const found = await readIfThere(join(data, "runs", id), "followed.json", formats.followed);
      if (found) return { followed: { ...found, date, score }, notes, problem: null };
    }
    return { followed: null, notes, problem: null };
  } catch (error) {
    if (!(error instanceof FileProblem)) throw error;
    return { followed: null, notes: null, problem: `${error.file}: ${error.message}` };
  }
}

async function readIfThere<T>(...file: Parameters<typeof readChecked<T>>): Promise<T | null> {
  try {
    return await readChecked(...file);
  } catch (error) {
    if (error instanceof FileProblem && error.missing) return null;
    throw error;
  }
}
