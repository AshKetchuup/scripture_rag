import type { Source } from "@/lib/api";

/**
 * A chunk is `id`, `chapter`, `verse` on three lines, then the verse in romanised Sanskrit
 * ending in `||2-47||`, then the commentator's text, which starts with the verse number
 * (`2.47 Thy right is to work only...`). The card header already carries the verse number
 * and the commentator, so show the Sanskrit and the commentary and nothing else.
 */
const VERSE_END = /\|\|\s*\d+\s*[-–]\s*\d+\s*\|\|\s*$/;
const LEADING_VERSE_NUMBER = /^\d+\.\d+(?:\s*[-–]\s*\d+)?\s+/;
const MAX_SANSKRIT_LINES = 8; // verses are one to four lines; a longer run means the layout is not what we expect

export interface Passage {
  /** Romanised Sanskrit of the verse; empty when the chunk has no recognisable verse line. */
  sanskrit: string;
  commentary: string;
}

export function splitPassage(source: Pick<Source, "id" | "chapter" | "verse" | "text">): Passage {
  const header = new Set(
    [source.id, source.chapter, source.verse].filter((field) => field !== null).map(String),
  );
  const lines = source.text.split("\n");
  let start = 0;
  while (start < lines.length && header.has(lines[start].trim())) start += 1;
  const body = lines.slice(start);

  const end = body.slice(0, MAX_SANSKRIT_LINES).findIndex((line) => VERSE_END.test(line.trim()));
  if (end === -1) {
    return { sanskrit: "", commentary: body.join("\n").trim().replace(LEADING_VERSE_NUMBER, "") };
  }

  return {
    sanskrit: body
      .slice(0, end + 1)
      .join("\n")
      .replace(VERSE_END, "")
      .trim(),
    commentary: body
      .slice(end + 1)
      .join("\n")
      .trim()
      .replace(LEADING_VERSE_NUMBER, ""),
  };
}
