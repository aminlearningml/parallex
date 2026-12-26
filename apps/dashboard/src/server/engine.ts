// Asks the Engine for something, by leaving a file. This is the only place where we write.

import { randomUUID } from "node:crypto";
import { rename, writeFile } from "node:fs/promises";
import { join } from "node:path";
import type { Engine } from "../shared/engine.ts";
import { FileProblem, type Formats, readChecked } from "./runs.ts";

const SILENT = 10_000; // After 10 seconds without a sign of life, there is no Engine.
const MISSING: Engine = { state: "missing", running: null, answered: [] };

export async function readEngine(data: string, formats: Formats, now = Date.now()) {
  try {
    const found = await readChecked(data, "progress.json", formats.progress);
    const { state, seen, running, answered } = found;
    // Also when "seen" can't be read as a time, we say it is missing.
    if (!(now - Date.parse(seen) <= SILENT)) return MISSING;
    return { state, running, answered } satisfies Engine;
  } catch (error) {
    if (error instanceof FileProblem) return MISSING;
    throw error;
  }
}

type Asked = { request: string } | { problem: string; status: 400 | 409 };

/** Leaves a request for the Engine, and returns its name. The Engine checks it again. */
export async function ask(data: string, formats: Formats, wish: unknown): Promise<Asked> {
  const now = new Date();
  const request: Record<string, unknown> = {
    ...Object(wish),
    format: 1,
    asked: now.toISOString(),
  };
  if (!formats.request(request)) {
    return { problem: "The Engine doesn't know this request.", status: 400 };
  }
  const { state } = await readEngine(data, formats);
  const { kind } = request;
  if (state === "missing") return { problem: "The Engine doesn't answer.", status: 409 };
  if (state === "off" && kind !== "on") return { problem: "The Engine is off.", status: 409 };
  // During a run, a mark can wait. The rest would only come as a surprise later.
  if (state === "running" && kind !== "mark" && kind !== "stop") {
    return { problem: "The Engine does one run at a time.", status: 409 };
  }
  // The time comes first, so the Engine does them in order.
  const name = `${now.toISOString().replace(/[:.]/g, "-")}-${randomUUID().slice(0, 8)}`;
  const file = join(data, "requests", name);
  // The Engine only looks at .json files, so it never reads half of one.
  await writeFile(`${file}.half`, JSON.stringify(request), { flag: "wx" });
  await rename(`${file}.half`, `${file}.json`);
  return { request: name };
}
