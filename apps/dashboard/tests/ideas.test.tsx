// Part 2 of "How it works": does the page show what the private file says, and nothing more?

import { writeFile } from "node:fs/promises";
import { join } from "node:path";
import { renderToStaticMarkup } from "react-dom/server";
import { beforeAll, expect, test } from "vitest";
import { Rich } from "../src/page/bars.tsx";
import { IdeasExplained } from "../src/page/Ideas.tsx";
import { stepsOf } from "../src/page/idea-steps.tsx";
import { makeApp } from "../src/server/app.ts";
import { type Formats, readFormats } from "../src/server/runs.ts";
import type { Idea, IdeasFile, IdeasFound, Reader } from "../src/shared/ideas.ts";
import { CONTRACTS, example, makeData } from "./example.ts";

let formats: Formats;
let file: IdeasFile;
let silence: Idea; // Stops at step 3.
let boredom: Idea; // Stops at step 4.
let surprise: Idea; // Waits at step 5.
beforeAll(async () => {
  formats = await readFormats(CONTRACTS);
  file = (await example("ideas")) as unknown as IdeasFile;
  [silence, boredom, surprise] = file.ideas as [Idea, Idea, Idea];
});

async function ask(content: string | null): Promise<IdeasFound> {
  const data = await makeData({});
  if (content !== null) await writeFile(join(data, "ideas.json"), content);
  return (await makeApp(data, formats).request("http://localhost/api/ideas")).json();
}

const walk = (idea: Idea, more: Partial<IdeasFile> = {}) =>
  stepsOf({ file: { ...file, ...more }, idea, follow: () => {} });
/** What step 1 to 6 shows. */
const draw = (idea: Idea, step: number, more: Partial<IdeasFile> = {}) =>
  renderToStaticMarkup(walk(idea, more)[step - 1]?.show);

test("the file comes from the data folder", async () => {
  expect(await ask(JSON.stringify(file))).toEqual({ ideas: file, problem: null });
});

test("without the file, the page says that it is missing", async () => {
  const found = await ask(null);

  expect(found).toEqual({ ideas: null, problem: null });
  expect(renderToStaticMarkup(<IdeasExplained found={found} />)).toContain("is missing");
});

test("a mistake in the file is named", async () => {
  const wrong = { ...file, reader: { ...file.reader, state: "maybe" } };

  expect((await ask(JSON.stringify(wrong))).problem).toContain("ideas.json");
});

test("the page shows every idea and every change", () => {
  const page = renderToStaticMarkup(<IdeasExplained found={{ ideas: file, problem: null }} />);

  for (const { result } of file.ideas) expect(page).toContain(result.replace("'", "&#x27;"));
  expect(page).toContain("A made-up change");
  expect(page).toContain("What changed since 1 January? (1)");
});

test("each idea says where it stops", () => {
  const short = (idea: Idea) => walk(idea).map((step) => step.short);

  expect(short(silence).slice(2)).toEqual([
    "No. It stops here",
    "Not reached",
    "Not reached",
    "Not reached",
  ]);
  expect(short(boredom)[3]).toBe("No big gap. It stops here");
  expect(short(surprise).slice(3)).toEqual(["1 big gap", "Waits for the exam", "Nothing yet"]);
});

test("a step that an idea did not reach shows no result", () => {
  expect(draw(silence, 4)).toContain("Silence did not come this far.");
  expect(draw(silence, 4)).toContain("follow <button");
  expect(draw(boredom, 6)).toContain("There was no big gap to explain.");
  expect(draw(surprise, 6)).not.toContain("did not come this far");
});

test("the page takes the decision from the file, and never decides itself", () => {
  const page = draw(surprise, 4);
  expect(page.match(/<b>big<\/b>/g)).toHaveLength(1);
  expect(page).toContain("maybe luck"); // Over the line with both filters, and still not big.
  expect(draw(silence, 3)).toContain("0.10 too low");
});

test("no big gap never means the same", () => {
  expect(draw(boredom, 4)).toContain("It does not mean “the same”");
});

test("the result of an exam needs only a new row in the file", () => {
  const exam = { name: "The exam", right: 2, of: 20, needed: 16, result: "failed" } as const;
  const failed: Reader = {
    ...file.reader,
    state: "stopped",
    short: "It stops here",
    next: "**We stop here.**",
    tests: [...file.reader.tests, exam],
  };

  const page = draw(surprise, 5, { reader: failed });
  expect(page).toContain("2 of 20, failed");
  expect(page).toContain("left:80%"); // What it needs.
  expect(page).toContain("<b>We stop here.</b>");
  expect(walk(surprise, { reader: failed })[4]).toMatchObject({
    short: "It stops here",
    look: "end",
  });
  expect(walk(surprise)[4]?.look).toBe("end waits");
});

test("the four checks follow the file", () => {
  const yes = (idea: Idea) => draw(idea, 6).match(/<b>Yes<\/b>/g)?.length;
  expect(yes(surprise)).toBe(1);
  expect(yes({ ...surprise, stop: 6, checks: 3 })).toBe(3);
});

test("a text can be bold and Persian, but never HTML", () => {
  const page = renderToStaticMarkup(<Rich>{"**سکوت** or دوست داشتن <img>"}</Rich>);

  expect(page).toContain('<b><bdi lang="fa">سکوت</bdi></b>');
  expect(page).toContain('<bdi lang="fa">دوست داشتن</bdi>');
  expect(page).toContain("&lt;img&gt;");
});
