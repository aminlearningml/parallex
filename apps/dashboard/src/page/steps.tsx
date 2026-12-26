// The six steps of the Engine in words. Every number and every result comes from the run, because
// this file is public and practice results are not.

import type { ReactNode } from "react";
import type { FollowedRun, Notes, Word, WordNotes } from "../shared/followed.ts";

export type Seen = {
  run: FollowedRun;
  word: Word;
  notes: Notes | null;
  /** The notes about this word. null: there are none, or they are not true any more. */
  note: WordNotes | null;
  /** The Persian word to compare with, in step 5. null: the first one. */
  chosen: string | null;
  choose: (word: string) => void;
};

type Step = {
  title: string;
  /** One line in the flowchart. */
  short: (seen: Seen) => ReactNode;
  question: string;
  show: (seen: Seen) => ReactNode;
  goesIn: (seen: Seen) => ReactNode;
  comesOut: (seen: Seen) => ReactNode;
  why: (seen: Seen) => ReactNode;
  wrong: (seen: Seen) => ReactNode;
  code: string;
};

export function isRight(word: Word, run: FollowedRun): boolean {
  return word.place <= run.needed_place;
}

export const Fa = ({ children }: { children: string }) => <bdi lang="fa">{children}</bdi>;

const count = (number: number) => number.toLocaleString("en-US");

/** 213,750,767 becomes "214 million". */
const roughly = (number: number) =>
  number >= 1e6 ? `${Math.round(number / 1e6)} million` : count(number);

type BarShown = { name: ReactNode; part: number; color?: "other" | "wrong"; children: ReactNode };

/** Bars that share their columns, so you can compare their lengths. */
const Bars = ({ children }: { children: ReactNode }) => <div className="how-bars">{children}</div>;

/** `part`: how much of the bar is filled, from 0 to 1. */
function Bar({ name, part, color, children }: BarShown) {
  return (
    <div className="how-bar">
      <span>{name}</span>
      <div>
        <i className={color} style={{ width: `${part * 100}%` }} />
      </div>
      <span>{children}</span>
    </div>
  );
}

/** Made-up sentences. The third part stands too far away to count. */
const EXAMPLES: Record<string, { before: string; after: string; far: string; near: string[] }> = {
  dog: {
    before: "Yesterday our",
    after: "chased the neighbour's cat under",
    far: "a table.",
    near: ["cat"],
  },
  old: {
    before: "My brother is seven years",
    after: "and he walks to school",
    far: "with his friend.",
    near: ["brother", "seven", "years", "school"],
  },
};

function Example({ asked }: { asked: string }) {
  const example = EXAMPLES[asked];
  if (!example) return null;
  const { before, after, far, near } = example;
  const words = (text: string) =>
    text.split(" ").map((word) => (
      <span key={word}>
        <span className={near.includes(word) ? "window hit" : "window"}>{word}</span>{" "}
      </span>
    ));
  const last = far.replace(".", "").split(" ").at(-1);
  return (
    <>
      <p className="example">
        {words(before)}
        <span className="window me">{asked}</span> {words(after)}
        <span className="far">{far}</span>
      </p>
      <p>
        <b>{near.length > 1 ? `${near.slice(0, -1).join(", ")} and ${near.at(-1)}` : near[0]}</b>{" "}
        {near.length > 1 ? "are near, so they count" : "is near, so it counts"}. <b>{last}</b> is
        too far away. <span className="small">(This sentence is made up.)</span>
      </p>
    </>
  );
}

const timesInWords = (times: number) =>
  times < 10 ? String(Math.round(times * 10) / 10) : String(Math.round(times));

function NearOrNot({ word, run }: Seen) {
  const most = Math.max(...word.near.map(({ times }) => Math.log(times)), 0.1);
  const [first] = word.near;
  const of1000 = (share: number) => Math.round(share * 1000);
  return (
    <>
      <p>
        Some words stand near everything. So the Engine asks: is this bridge word near{" "}
        <b>{word.asked}</b> <b>more often than by chance</b>?
      </p>
      <Bars>
        {word.near.map(({ bridge, times }) => {
          const more = times > 1.05; // Under this, it would say "1 times more".
          return (
            <Bar
              key={bridge}
              name={<b>{bridge}</b>}
              part={more ? Math.log(times) / most : 0}
              color={more ? undefined : "other"}
            >
              {more ? `${timesInWords(times)} times more` : "not more"}
            </Bar>
          );
        })}
      </Bars>
      <p className="small">
        Each bar grows more slowly than its number, or the big ones would hide the small ones.
      </p>
      {first && (
        <p>
          Example: {first.bridge} is near {word.asked} in about {of1000(first.share)} of 1,000 uses.
          By chance, that would be about {of1000(first.by_chance)}.
        </p>
      )}
      <p>
        All {run.bridge_words} answers together are the <b>fingerprint</b> of the word.
      </p>
    </>
  );
}

const English = ({ word, notes }: { word: string; notes: Notes | null }) =>
  notes?.english[word] ? <small className="small">{notes.english[word]}</small> : null;

function Compare({ word, run, notes, chosen, choose }: Seen) {
  const other = word.compared.find((each) => each.word === chosen) ?? word.compared[0];
  if (!other) return null;
  const most = Math.max(
    ...word.bridge.flatMap(({ strength, others }) => [strength, ...Object.values(others)]),
    0.1,
  );
  const wide = (strength: number) => ({ width: `${(strength / most) * 100}%` });
  return (
    <>
      <p>
        Choose a Persian word and compare it with <b>{word.asked}</b>. If a bridge word is long on
        both sides, or short on both sides, the two words are alike there.
      </p>
      {/* biome-ignore lint/a11y/useSemanticElements: a fieldset can't stand in one line */}
      <div className="pick" role="group" aria-label="Choose a Persian word">
        {word.compared.map((each) => (
          <button
            type="button"
            key={each.word}
            aria-pressed={each === other}
            onClick={() => choose(each.word)}
          >
            <Fa>{each.word}</Fa> <English word={each.word} notes={notes} />
          </button>
        ))}
      </div>
      <div className="twin head">
        <span>{word.asked}</span>
        <span />
        <Fa>{other.word}</Fa>
      </div>
      {word.bridge.map(({ en, fa, strength, others }) => {
        const hidden = en === word.asked || fa === other.word;
        return (
          <div key={en} className={hidden ? "twin hidden" : "twin"}>
            <i className="left" style={wide(hidden ? 0 : strength)} />
            <span>
              {en} <Fa>{fa}</Fa>
            </span>
            {hidden ? (
              <small>hidden in this test</small>
            ) : (
              <i style={wide(others[other.word] ?? 0)} />
            )}
          </div>
        );
      })}
      <p className="how-note">
        <b>Score: {other.score.toFixed(2)}.</b> 1 means the same shape, and about 0 means not
        related.
      </p>
      <p className="small">
        These are {word.bridge.length} of the {run.bridge_words} bridge words. The score uses all of
        them, except a hidden one: a word can't be a clue for itself.
      </p>
    </>
  );
}

function Checked({ word, run, notes, note }: Seen) {
  const right = isRight(word, run);
  const first = word.compared.filter(({ place }) => place <= run.needed_place);
  const later = word.compared.filter(({ place }) => place > run.needed_place);
  const most = Math.max(...word.compared.map(({ score }) => score), 0.1);
  const bar = ({ word: fa, place, score }: Word["compared"][number], color?: "other" | "wrong") => (
    <Bar
      key={fa}
      name={
        <>
          {place}. <Fa>{fa}</Fa> <English word={fa} notes={notes} />
        </>
      }
      part={Math.max(0, score) / most}
      color={color}
    >
      {score.toFixed(2)}
    </Bar>
  );
  return (
    <>
      <p>
        The Engine puts all {run.choices} Persian words in order of their score. We know the right
        one: <Fa>{word.correct}</Fa>. It must be in the first {run.needed_place}.
      </p>
      <Bars>
        {first.map((each) => bar(each, each.word === word.correct ? undefined : "other"))}
        <p className="cut small">Only the first {run.needed_place} count</p>
        {later.map((each) => bar(each, "wrong"))}
      </Bars>
      <p className={right ? "how-note" : "how-note wrong"}>
        <b>{right ? "Right." : "Wrong."}</b>{" "}
        {!right && note?.answer && <b>What we think happened: </b>}
        {note?.answer ?? (
          <>
            <Fa>{word.correct}</Fa> is number {word.place}.
          </>
        )}
      </p>
    </>
  );
}

export const STEPS: Step[] = [
  {
    title: "Read texts",
    short: () => "About 3 times as many Persian texts as English ones",
    question: "Read real texts from the web",
    show: () => (
      <>
        <p>
          The Engine takes texts by chance from two big public collections of web pages, one in
          English and one in Persian. They are not translations of each other.
        </p>
        <Bars>
          <Bar name="Persian" part={1}>
            about 3 times as many
          </Bar>
          <Bar name="English" part={1 / 3}>
            fewer texts
          </Bar>
        </Bars>
        <p className="small">
          We take more Persian texts, because step 2 throws more of them away.
        </p>
      </>
    ),
    goesIn: () => "Two public collections of web pages",
    comesOut: () => "Texts, each with its web address",
    why: () => "We want to see how people really use a word, not what a dictionary says.",
    wrong: () =>
      "We read only a small part of the web. If a use of a word is rare there, we can miss it.",
    code: "corpus",
  },
  {
    title: "Keep native texts",
    short: ({ run: { texts } }) =>
      `${roughly(texts.en.words)} English and ${roughly(texts.fa.words)} Persian words left`,
    question: "Throw away texts that look translated",
    show: () => (
      <>
        <p>
          A small program gives each Persian text a mark. Only texts that look like they were{" "}
          <b>written</b> in Persian stay.
        </p>
        <Bars>
          <Bar name="Kept" part={0.36}>
            a bit more than a third
          </Bar>
          <Bar name="Left out" part={0.64} color="other">
            the rest
          </Bar>
        </Bars>
        <p className="small">
          Persian texts, roughly. The exact numbers for each reason were not saved.
        </p>
        <p>
          Copies, health pages, porn and foreign news sites go out too. After this step both
          languages have about the same number of words.
        </p>
      </>
    ),
    goesIn: () => "All texts from step 1",
    comesOut: ({ run: { texts } }) =>
      `${roughly(texts.fa.words)} Persian and ${roughly(texts.en.words)} English words`,
    why: () =>
      "A translated text is partly English in Persian words. With those texts, the two languages would look more alike than they are.",
    wrong: () =>
      "The filter only guesses. Some translated texts still get through, and some good texts are lost.",
    code: "corpus",
  },
  {
    title: "Count the neighbours",
    short: ({ word }) => `${word.asked} was used ${count(word.en.uses)} times`,
    question: "Look at the words on each side",
    show: ({ word, run }) => (
      <>
        <p>
          The Engine goes to every place where <b>{word.asked}</b> is used. It looks at {run.window}{" "}
          words before it and {run.window} words after it:
        </p>
        <Example asked={word.asked} />
        <p>
          It only counts <b>{run.bridge_words} bridge words</b>. For those we already know the
          Persian word, such as cat and <Fa>گربه</Fa>. They are the bridge between the languages.
        </p>
        <p>
          It did this for {count(word.en.uses)} uses of <b>{word.asked}</b> on{" "}
          {count(word.en.sites)} websites. For the Persian words it does the same:{" "}
          <Fa>{word.correct}</Fa> was used {count(word.fa.uses)} times.
        </p>
      </>
    ),
    goesIn: () => "The texts that are left",
    comesOut: () => "For each word: how often each bridge word stands near it",
    why: () =>
      "Words with a similar meaning have similar neighbours. Each website counts once, so one big website can't decide everything.",
    wrong: () =>
      "The Engine sees words, not meanings. If a word has two meanings, their neighbours get mixed.",
    code: "learning",
  },
  {
    title: "More than chance?",
    short: ({ word: { near } }) => {
      const [first] = near;
      if (!first) return "Which neighbours are special?";
      return `${first.bridge} is near it ${timesInWords(first.times)} times more than by chance`;
    },
    question: "Which neighbours are special?",
    show: (seen) => <NearOrNot {...seen} />,
    goesIn: () => "The counts from step 3",
    comesOut: ({ run }) => `A fingerprint: ${run.bridge_words} numbers for each word`,
    why: ({ note }) =>
      note?.chance ??
      "A rare word that keeps coming back says more than a common word that is everywhere.",
    wrong: ({ word, run }) => (
      <>
        With too few uses, a fingerprint is just luck. So the Engine makes it twice, from two halves
        of the websites, and compares them. Under {run.needed_self_match} it says “not enough text”.
        Here it was {word.en.self_match.toFixed(2)} for {word.asked} and{" "}
        {word.fa.self_match.toFixed(2)} for <Fa>{word.correct}</Fa>.
      </>
    ),
    code: "comparison",
  },
  {
    title: "Compare fingerprints",
    short: ({ run }) => `Compared with ${run.choices} Persian words`,
    question: "Which Persian word has the same fingerprint?",
    show: (seen) => <Compare {...seen} />,
    goesIn: () => "The fingerprints of all words",
    comesOut: ({ run }) => `A score for each of the ${run.choices} Persian words`,
    why: () =>
      "Now we can compare words from two languages without any translated text. The bridge words are the only thing they share.",
    wrong: ({ note }) => note?.compare ?? "Words of the same kind look alike.",
    code: "comparison",
  },
  {
    title: "Check the answer",
    short: ({ word, run }) => (
      <>
        <Fa>{word.correct}</Fa> is{" "}
        {isRight(word, run) ? `number ${word.place}. Right` : `only number ${word.place}. Wrong`}
      </>
    ),
    question: "Is the right word one of the first?",
    show: (seen) => <Checked {...seen} />,
    goesIn: ({ run }) => `${run.choices} Persian words with their scores`,
    comesOut: () => "Right or wrong",
    why: () =>
      "These are words with a known answer. If the Engine fails here, we can't trust it with a harder idea.",
    wrong: ({ word, run }) =>
      isRight(word, run)
        ? "A right answer in practice is not proof. We used these words to improve the Engine, so the exam has new words."
        : "“Wrong” does not always mean a broken Engine. The two languages may really divide the work differently.",
    code: "evals",
  },
];
