// How far each idea came. For part 2 of the view "How it works".

import type { IdeasFound } from "../shared/ideas.ts";
import { FileProblem, type Formats, readChecked } from "./runs.ts";

export async function readIdeas(data: string, formats: Formats): Promise<IdeasFound> {
  try {
    return { ideas: await readChecked(data, "ideas.json", formats.ideas), problem: null };
  } catch (error) {
    if (!(error instanceof FileProblem)) throw error;
    return { ideas: null, problem: error.missing ? null : `ideas.json: ${error.message}` };
  }
}
