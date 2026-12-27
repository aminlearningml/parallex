// The six steps of an idea in words. Every number and every result comes from data/ideas.json,
// because this file is public and results are not.

import type { ReactNode } from "react";
import type { Gap, Idea, IdeasFile } from "../shared/ideas.ts";
import { Bar, Bars, Fa, Rich, roughly } from "./bars.tsx";
import type { Shown } from "./Walk.tsx";

/** The lines that we chose before we saw any idea (RFC-003, RFC-004). */
const NEEDED = { uses: "15 of them", selfMatch: 0.4, gap: 2 };

const CHECKS = [
  "It is big with both filters",
  "The sentences show no other meaning",
  "It comes back in Wikipedia",
  "Two people have checked it",
];

type Seen = {
  file: IdeasFile;
  idea: Idea;
  /** Follow another idea, at this step (from 0). */
  follow: (name: string, step: number) => void;
};

export const capital = (text: string) => text.charAt(0).toUpperCase() + text.slice(1);

const Word = ({ children }: { children: string }) =>
  /[\u0600-\u06ff]/.test(children) ? <Fa>{children}</Fa> : <b>{children}</b>;

const Note = ({ children }: { children: ReactNode }) => <p className="how-note">{children}</p>;

export function stepsOf(seen: Seen): Shown[] {
  const { idea, file } = seen;
  const { stop } = idea;
  const steps: Shown[] = [
    {
      title: "Choose the words",
      short: `${idea.words.length} words`,
      question: "Which words belong to this idea?",
      show: <Chosen idea={idea} />,
      goesIn: "Words that could belong to the idea",
      comesOut: "A short list of words for each language",
      why: "If we forget a word, it looks as if a language misses something. That is why we need all the words.",
      wrong: "An AI, Claude, read these uses. No linguist has checked it.",
      code: "word-lists",
    },
    {
      title: "Count, two times",
      short: "Persian texts are chosen in two ways",
      question: "Choose the Persian texts in two ways",
      show: <TwoWays idea={idea} />,
      goesIn: "Web texts in both languages",
      comesOut:
        "For each word: how often each bridge word stands near it, counted two times for Persian",
      why: "Each filter makes another kind of mistake. When both say the same, we trust it more.",
      wrong: "Both filters can still be wrong in the same way.",
      code: "corpus, learning",
    },
    {
      title: "Enough text?",
      short: stop === 3 ? "No. It stops here" : "Yes, all words are clear",
      question: "Do we see each word clearly enough?",
      show: <Enough idea={idea} />,
      goesIn: "The counts from step 2",
      comesOut: "“Clear” or “we can't tell”",
      why: "With too little text, a gap can be just luck. “We can't tell” is an honest answer.",
      wrong: "For rare words this number jumps up and down. More text does not always help.",
      code: "comparison",
    },
    {
      title: "Is there a big gap?",
      short: stop < 4 ? "Not reached" : stop === 4 ? "No big gap. It stops here" : bigGaps(idea),
      question: "Is a bridge word much closer in one language?",
      show: <Gaps idea={idea} power={file.power} />,
      goesIn: "The fingerprints of the words of this idea",
      comesOut: "The bridge words with a big gap, or “no big gap”",
      why: "Two languages are never exactly the same. So we need one line, chosen before we saw any of these ideas.",
      wrong: (
        <Rich>
          {file.gap_warning ?? "A gap is only a place to look. It is not a difference yet."}
        </Rich>
      ),
      code: "comparison",
    },
    {
      title: "Why is it there?",
      short: stop < 5 ? "Not reached" : file.reader.short,
      question: "Why do these words stand together?",
      show: <Why file={file} />,
      goesIn: "Real sentences behind each big gap",
      comesOut: "“Another meaning”, “a candidate”, or “no clear reason”",
      why: "A gap can have a boring reason: a word has a second meaning. Then it says nothing about the idea.",
      wrong:
        "An AI can sound sure and still be wrong. So it takes an exam first, and the Engine does the counting.",
      code: "evidence",
    },
    {
      title: "What may we say?",
      short:
        stop < 5
          ? "Not reached"
          : passed(idea) < CHECKS.length
            ? "Nothing yet"
            : "It got through all checks",
      question: "When is it a real difference?",
      show: <MaySay idea={idea} />,
      goesIn: "Gaps with a tested reason",
      comesOut: "A difference that we may show, with real sentences",
      why: "We look in Wikipedia last. If we looked first, it could change how we read the sentences.",
      wrong:
        "A gap can come back in Wikipedia and still have a boring reason. And it never shows what people think.",
      code: "evidence",
    },
  ];
  return steps.map((step, n) => ({
    ...step,
    look: lookOf(n + 1, seen),
    show: reached(n + 1, stop) ? step.show : <NotReached {...seen} step={n} show={step.show} />,
  }));
}

/** An idea with a big gap shows step 6 too: what is still missing? */
const reached = (step: number, stop: number) => step <= stop || (step === 6 && stop === 5);

function lookOf(step: number, { idea, file }: Seen): string | undefined {
  if (step > idea.stop) return "far";
  if (step < idea.stop) return undefined;
  return step === 5 && file.reader.state !== "stopped" ? "end waits" : "end";
}

const bigGaps = ({ gaps }: Idea) => `${gaps?.big ?? 0} big ${gaps?.big === 1 ? "gap" : "gaps"}`;

/** Of the four last checks. A big gap is the first one. */
const passed = ({ checks, stop }: Idea) => checks ?? (stop >= 5 ? 1 : 0);

function NotReached({ idea, file, follow, step, show }: Seen & { step: number; show: ReactNode }) {
  const other = file.ideas.find(({ stop }) => stop >= 5);
  const general = step === 4; // Step 5 explains itself without an idea.
  return (
    <>
      <Note>
        <b>{capital(idea.name)} did not come this far.</b>{" "}
        {idea.stop === 3 ? "We saw too little text." : "There was no big gap to explain."}
      </Note>
      {general && show}
      {!general && other && (
        <p>
          To see what this step does, follow{" "}
          <button type="button" className="plain" onClick={() => follow(other.name, step)}>
            {other.name}
          </button>
        </p>
      )}
    </>
  );
}

function Chosen({ idea }: { idea: Idea }) {
  return (
    <>
      <p>
        An idea can have several words in each language. We don't choose them by feeling. We read{" "}
        <b>20 real uses</b> of a word, picked by chance. A word stays only if at least {NEEDED.uses}{" "}
        are about the idea.
      </p>
      <Bars>
        {idea.words.map(({ word, about, read }) => (
          <Bar key={word} name={<Word>{word}</Word>} part={about / read}>
            {about} of {read}
          </Bar>
        ))}
      </Bars>
      <Note>
        <Rich>{idea.left_out}</Rich>
      </Note>
    </>
  );
}

function TwoWays({ idea: { texts } }: { idea: Idea }) {
  return (
    <>
      <p>
        The filter against translated texts makes mistakes. So we choose the Persian texts{" "}
        <b>two times</b>, and count both:
      </p>
      <div className="split">
        <div className="box">
          <h3>Strict filter</h3>
          <p>
            Leaves out everything that looks translated. <b>{roughly(texts.strict)} words</b> are
            left.
          </p>
          <p className="small">
            Its mistake: it also drops good texts. So it can show a gap that isn't real.
          </p>
        </div>
        <div className="box">
          <h3>Simple filter</h3>
          <p>
            Leaves out only texts with a clear sign. <b>{roughly(texts.simple)} words</b> are left.
          </p>
          <p className="small">
            Its mistake: some translated texts stay in. So it can hide a gap that is real.
          </p>
        </div>
      </div>
      <p>
        English has one way: {roughly(texts.en)} words. Only what <b>both</b> Persian counts show
        will count in step 4.
      </p>
      <h3>Two words can be one word</h3>
      <p className="example" dir="rtl" lang="fa">
        <span className="window">من</span> <span className="window">خواهرم</span>{" "}
        <span className="window">را</span> <span className="window me">دوست دارم</span>
      </p>
      <p>
        “I love my sister.” In Persian, to love is <Fa>دوست داشتن</Fa>: friend + have. The Engine
        now counts it as one word, so it doesn't see a friend here.{" "}
        <span className="small">(This sentence is made up.)</span>
      </p>
    </>
  );
}

function Enough({ idea }: { idea: Idea }) {
  return (
    <>
      <p>
        The Engine cuts the websites of a word in two halves, and compares the word{" "}
        <b>with itself</b>. If the halves don't look alike, we saw too little of it. The line is{" "}
        {NEEDED.selfMatch}.
      </p>
      <Bars>
        {idea.words.map(({ word, self_match, clear }) => (
          <Bar
            key={word}
            name={<Word>{word}</Word>}
            part={Math.max(0, self_match)}
            color={clear ? undefined : "wrong"}
            limit={NEEDED.selfMatch}
          >
            {self_match.toFixed(2)}
            {!clear && " too low"}
          </Bar>
        ))}
      </Bars>
      <p className="small">The numbers of the strict filter. The dashed line is the limit.</p>
      {idea.stop === 3 && idea.note && (
        <Note>
          <Rich>{idea.note}</Rich>
        </Note>
      )}
    </>
  );
}

function Gaps({ idea, power }: { idea: Idea; power: IdeasFile["power"] }) {
  const { gaps } = idea;
  if (!gaps) return null;
  const all = [...gaps.persian, ...gaps.english].flatMap(({ strict, simple }) => [strict, simple]);
  const most = Math.max(NEEDED.gap, ...all) * 1.08;
  const row = ({ en, fa, strict, simple, mark }: Gap) => (
    <Bar
      key={en}
      name={
        <span className={mark === "big" ? "is-big" : undefined}>
          {en} <Fa>{fa}</Fa>
        </span>
      }
      part={[Math.max(0, strict) / most, Math.max(0, simple) / most]}
      limit={NEEDED.gap / most}
    >
      {mark === "big" ? <b>big</b> : mark && <small>{mark}</small>}
    </Bar>
  );
  return (
    <>
      <p>
        The Engine compares the idea with the bridge words, as in part 1. A gap is big when it is
        over the line of {NEEDED.gap.toFixed(1)} <b>with both filters</b>, and is not luck.
      </p>
      <p className="key small">
        <span>
          <i /> strict filter
        </span>
        <span>
          <i className="other" /> simple filter
        </span>
        <span>dashed line: the limit</span>
      </p>
      <Bars>
        <h3>Closer in Persian</h3>
        {gaps.persian.map(row)}
        <h3>Closer in English</h3>
        {gaps.english.map(row)}
      </Bars>
      <p className="small">The three largest in each direction with the strict filter.</p>
      {gaps.note && (
        <p>
          <Rich>{gaps.note}</Rich>
        </p>
      )}
      <Note>
        {idea.stop === 4 ? (
          <>
            <b>No big gap.</b> The idea is probably not <b>completely</b> different in these texts.
            But a smaller difference can be hidden. It does not mean “the same”.
          </>
        ) : (
          <Rich>{idea.note ?? ""}</Rich>
        )}
      </Note>
      <h3>How big a difference can the Engine see?</h3>
      <p>We tested it with feelings that we made different on purpose. It saw the difference:</p>
      <Bars>
        {power.map(({ name, seen, of }) => (
          <Bar key={name} name={name} part={seen / of} color="other">
            {seen} of {of}
          </Bar>
        ))}
      </Bars>
    </>
  );
}

function Why({ file: { reader } }: { file: IdeasFile }) {
  return (
    <>
      <p>
        Only real sentences can show the reason. Reading them is a job for a free AI model on your
        Mac. It never writes a reason. It only <b>picks a meaning</b> from a dictionary:
      </p>
      <div className="box">
        <p>
          “She sat in the front <b>seat</b> of the car.” <span className="small">(made up)</span>
        </p>
        <p>
          <b>1.</b> a place to sit <b>2.</b> a place in a parliament <b>0.</b> none of these
        </p>
        <p>
          The AI answers: <b>1</b>
        </p>
      </div>
      <p>
        Then the Engine counts. If 8 of 10 new sentences show <b>another meaning</b> of the word,
        the gap is not about our idea.
      </p>
      <h3>May this AI do the job? First it must pass a test</h3>
      <p>
        We hide a word on purpose. The AI and the Engine must find it. The dashed line shows how
        many are needed.
      </p>
      <Bars>
        {reader.tests.map(({ name, right, of, needed, result }) => (
          <Bar
            key={name}
            name={name}
            part={right / of}
            limit={needed / of}
            color={result === "passed" ? undefined : "wrong"}
          >
            {right} of {of}, {result}
          </Bar>
        ))}
      </Bars>
      {reader.note && (
        <p className="small">
          <Rich>{reader.note}</Rich>
        </p>
      )}
      <p className={reader.state === "stopped" ? "how-note wrong" : "how-note"}>
        <Rich>{reader.next}</Rich>
      </p>
    </>
  );
}

function MaySay({ idea }: { idea: Idea }) {
  return (
    <>
      <p>A gap must get through all of these, in this order:</p>
      <ol className="checks">
        {CHECKS.map((check, n) => (
          <li key={check} className="box">
            <span>
              {n + 1}. {check}
            </span>
            <b>{n < passed(idea) ? "Yes" : "Not yet"}</b>
          </li>
        ))}
      </ol>
      {idea.today && (
        <Note>
          <b>What we can say today about {idea.name}:</b> <Rich>{idea.today}</Rich>
        </Note>
      )}
    </>
  );
}
