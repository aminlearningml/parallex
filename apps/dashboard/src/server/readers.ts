// Reads how the AI models do. The Engine marked their answers, and we only pass them on.

import type { ModelAnswer, ModelDetails, ModelTest, ModelTests, Needed } from "../shared/reader.ts";
import { FileProblem, type Formats, readChecked } from "./runs.ts";

export type ReadersFile = { needed: Needed; tests: (ModelTest & { answers: ModelAnswer[] })[] };

const read = (data: string, formats: Formats) => readChecked(data, "readers.json", formats.readers);

/** Every test, without its answers: those are only for the pop-up. */
export async function readTests(data: string, formats: Formats): Promise<ModelTests> {
  try {
    const { needed, tests } = await read(data, formats);
    return { needed, tests: tests.map(({ answers: _, ...test }) => test), problem: null };
  } catch (error) {
    if (!(error instanceof FileProblem)) throw error;
    const problem = error.missing ? null : `readers.json: ${error.message}`;
    return { needed: null, tests: [], problem };
  }
}

/** One test with all its answers. null: there is no such test. */
export async function readTest(
  data: string,
  id: string,
  formats: Formats,
): Promise<ModelDetails | null> {
  try {
    const { needed, tests } = await read(data, formats);
    const test = tests.find((each) => each.id === id);
    return test ? { ...test, needed } : null;
  } catch (error) {
    if (error instanceof FileProblem) return null;
    throw error;
  }
}
