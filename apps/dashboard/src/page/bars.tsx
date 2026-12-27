// Small parts that both halves of "How it works" use.

import type { ReactNode } from "react";

export const Fa = ({ children }: { children: string }) => <bdi lang="fa">{children}</bdi>;

const PERSIAN = /([\u0600-\u06ff]+(?:[ \u200c][\u0600-\u06ff]+)*)/;

/** Text from a file. **Two stars** make it bold, and Persian gets its own direction. */
export function Rich({ children }: { children: string }) {
  return children.split(/\*\*(.+?)\*\*/).map((part, n) => {
    const inside = part.split(PERSIAN).map((piece, at) =>
      // biome-ignore lint/suspicious/noArrayIndexKey: the pieces never move
      at % 2 ? <Fa key={at}>{piece}</Fa> : piece,
    );
    // biome-ignore lint/suspicious/noArrayIndexKey: the pieces never move
    return n % 2 ? <b key={n}>{inside}</b> : <span key={n}>{inside}</span>;
  });
}

/** 213,750,767 becomes "214 million". */
export function roughly(number: number): string {
  if (number >= 1e9) return `${(number / 1e9).toFixed(1)} billion`;
  return number >= 1e6 ? `${Math.round(number / 1e6)} million` : number.toLocaleString("en-US");
}

/** Bars that share their columns, so you can compare their lengths. */
export const Bars = ({ children }: { children: ReactNode }) => (
  <div className="how-bars">{children}</div>
);

type Color = "other" | "wrong";
type BarShown = {
  name: ReactNode;
  /** How much of the bar is filled, from 0 to 1. Two parts make two thin bars. */
  part: number | [number, number];
  color?: Color;
  /** Where the dashed line stands, from 0 to 1. */
  limit?: number;
  children: ReactNode;
};

export function Bar({ name, part, color, limit, children }: BarShown) {
  const width = (share: number) => ({ width: `${share * 100}%` });
  return (
    <div className="how-bar">
      <span>{name}</span>
      <div>
        {typeof part === "number" ? (
          <i className={color} style={width(part)} />
        ) : (
          <>
            <i className="thin" style={width(part[0])} />
            <i className="thin other" style={width(part[1])} />
          </>
        )}
        {limit !== undefined && <u style={{ left: `${limit * 100}%` }} />}
      </div>
      <span>{children}</span>
    </div>
  );
}
