import { useEffect, useState } from "react";
import type { ChangedWords, Run } from "../shared/run.ts";
import { listOf, settingsChanged, smallerChanges } from "./different.ts";

const kindOf = ({ kind }: Run) => (kind === "practice" ? "practice run" : "exam");

/** What changed since the run before: the settings, the result and the words. Never what caused it. */
export function Since({ run, before }: { run: Run; before: Run | undefined }) {
  if (!before) {
    return (
      <section>
        <h3>What changed?</h3>
        <p>
          This is the first {kindOf(run)}
          {run.kind === "practice" ? "" : " of its kind"}, so there is nothing to compare.
        </p>
      </section>
    );
  }
  const settings = settingsChanged(before, run);
  const smaller = smallerChanges(before, run);
  return (
    <section>
      <h3>What changed since the {kindOf(run)} before?</h3>
      {settings.length > 0 && (
        <ul className="settings">
          {settings.map(({ name, from, to }) => (
            <li key={name}>
              <strong>{name}:</strong> from {from} to {to}
            </li>
          ))}
        </ul>
      )}
      {smaller.length > 0 && (
        <p>
          {settings.length > 0 ? "Also changed" : "Only smaller things"}: {listOf(smaller)}.
          {settings.length + smaller.length > 1 && " We can't tell which one did it."}
        </p>
      )}
      {settings.length + smaller.length === 0 && <p>Nothing that the Engine saves.</p>}
      <p>
        Before: {rightOf(before)}. After: <strong>{rightOf(run)}</strong>.
      </p>
      {run.kind === "practice" ? (
        <Words key={`${before.id} ${run.id}`} before={before.id} after={run.id} />
      ) : (
        <p>Other words, so we can't compare them one by one.</p>
      )}
    </section>
  );
}

function rightOf({ score }: Run): string {
  return score ? `${score.right} of ${score.counted} right` : "no result";
}

function Words({ before, after }: { before: string; after: string }) {
  const [words, setWords] = useState<ChangedWords | null>(null);
  const [lost, setLost] = useState(false);
  useEffect(() => {
    const stop = new AbortController();
    const [now, old] = [after, before].map(encodeURIComponent);
    fetch(`/api/runs/${now}/since/${old}`, { signal: stop.signal })
      .then(async (answer) => {
        if (!answer.ok) throw new Error(answer.statusText);
        setWords(await answer.json());
      })
      .catch(() => {
        if (!stop.signal.aborted) setLost(true);
      });
    return () => stop.abort();
  }, [before, after]);

  if (lost) return <p>We can't show which words changed, because the server gave no answer.</p>;
  return words && <WordList words={words} />;
}

export function WordList({ words }: { words: ChangedWords }) {
  const lists = [
    { name: "Now right", color: "right", found: words.nowRight },
    { name: "Now wrong", color: "wrong", found: words.nowWrong },
    { name: "Now too little text", color: "not-enough-text", found: words.nowTooLittle },
  ].filter(({ found }) => found.length > 0);
  if (lists.length === 0) return <p>No word went from right to wrong, or back.</p>;
  return (
    <ul className="moved">
      {lists.map(({ name, color, found }) => (
        <li key={name} className={color}>
          <strong>{name}</strong>
          <bdi>{found.join(", ")}</bdi>
        </li>
      ))}
    </ul>
  );
}
