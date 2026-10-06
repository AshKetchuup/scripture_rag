/**
 * Turn the model's inline citations into links to the sources shown under the answer.
 *
 * The prompt asks for `(chapter.verse, Commentator)`, e.g. `(2.47, Shankara)`. This also
 * accepts the variants a model drifts into: a verse range `(2.47-48, Shankara)`, several
 * commentators `(2.47, Shankara and Sivananda)`, several citations `(2.47, Shankara; 18.66,
 * Ramanuja)`, the passage-header form `[BG2.47 | Shankara]`, name first `(Shankara, 2.47)` and
 * verse only `(2.47)`.
 *
 * A citation only becomes a link when EVERY part of it matches a source that was retrieved for
 * this answer. Anything else (a verse that was not retrieved, "(see below)") is left as the
 * plain text the model wrote, so a link always leads somewhere real.
 */

import type { Source } from "@/lib/api";

export const COMMENTATOR_NAMES: Record<string, string> = {
  raman: "Ramanuja",
  sankar: "Shankara",
  prabhu: "Prabhupada",
  abhinav: "Abhinavagupta",
  siva: "Sivananda",
};

// What a model might call each commentator, normalised: lowercase letters only, honorifics removed.
const ALIASES: Record<string, string> = {
  shankara: "sankar",
  shankaracharya: "sankar",
  sankara: "sankar",
  sankaracharya: "sankar",
  ramanuja: "raman",
  ramanujacharya: "raman",
  prabhupada: "prabhu",
  abhinavagupta: "abhinav",
  abhinava: "abhinav",
  sivananda: "siva",
  shivananda: "siva",
};

const HONORIFICS = /\b(swami|sri|shri|srila|adi|acharya)\b/g;

function commentatorKey(name: string): string | null {
  const normalised = name.toLowerCase().replace(HONORIFICS, "").replace(/[^a-z]/g, "");
  return ALIASES[normalised] ?? null;
}

export type Segment =
  | { type: "text"; value: string }
  | { type: "cite"; label: string; source: number };

interface Resolved {
  label: string;
  source: number;
}

const GROUP = /\(([^()]{3,160})\)|\[([^[\]]{3,160})\]/g;

// `2.47`, `BG2.47`, `2.47-48`, optionally followed by `, names` or `| names`
const VERSE_FIRST = /^(?:BG\s*)?(\d{1,2})\.(\d{1,3})(?:\s*-\s*(\d{1,3}))?(?:\s*[,|]\s*(.+))?$/i;
// `Shankara, 2.47`
const NAME_FIRST = /^(.+?)\s*[,|]\s*(?:BG\s*)?(\d{1,2})\.(\d{1,3})(?:\s*-\s*(\d{1,3}))?$/i;
// the chunk id as it appears in the data: `BG2.47::sankar`
const CHUNK_ID = /^BG\s*(\d{1,2})\.(\d{1,3})::(\w+)$/i;

function findSource(
  sources: Source[],
  chapter: number,
  from: number,
  to: number,
  key: string | null,
): number {
  return sources.findIndex(
    (source) =>
      Number(source.chapter) === chapter &&
      Number(source.verse) >= from &&
      Number(source.verse) <= to &&
      (key === null || source.commentator === key),
  );
}

function verseLabel(chapter: number, from: number, to: number): string {
  return to > from ? `${chapter}.${from}-${to}` : `${chapter}.${from}`;
}

/** What a citation clause says, before it is checked against any source. */
interface Clause {
  chapter: number;
  from: number;
  to: number;
  /** Storage keys of the named commentators; empty for a verse-only citation. */
  keys: string[];
}

/** Parse one clause, or null if it is not a citation: unknown commentator, backwards range, wrong shape. */
function parseClause(clause: string): Clause | null {
  const trimmed = clause.trim();

  const byId = CHUNK_ID.exec(trimmed);
  if (byId) {
    const key = byId[3].toLowerCase();
    if (!(key in COMMENTATOR_NAMES)) return null;
    const verse = Number(byId[2]);
    return { chapter: Number(byId[1]), from: verse, to: verse, keys: [key] };
  }

  let chapter: number;
  let from: number;
  let to: number;
  let nameList: string | undefined;

  const verseFirst = VERSE_FIRST.exec(trimmed);
  const nameFirst = verseFirst ? null : NAME_FIRST.exec(trimmed);
  if (verseFirst) {
    chapter = Number(verseFirst[1]);
    from = Number(verseFirst[2]);
    to = verseFirst[3] ? Number(verseFirst[3]) : from;
    nameList = verseFirst[4];
  } else if (nameFirst) {
    nameList = nameFirst[1];
    chapter = Number(nameFirst[2]);
    from = Number(nameFirst[3]);
    to = nameFirst[4] ? Number(nameFirst[4]) : from;
  } else {
    return null;
  }
  if (to < from) return null;
  if (nameList === undefined) return { chapter, from, to, keys: [] };

  const names = nameList.split(/\s*(?:,|&|\band\b|\/)\s*/i).filter(Boolean);
  if (names.length === 0) return null;
  const keys: string[] = [];
  for (const name of names) {
    const key = commentatorKey(name);
    if (key === null) return null;
    keys.push(key);
  }
  return { chapter, from, to, keys };
}

function resolveClause(clause: string, sources: Source[]): Resolved[] | null {
  const parsed = parseClause(clause);
  if (parsed === null) return null;
  const { chapter, from, to, keys } = parsed;
  const base = verseLabel(chapter, from, to);

  // Verse only: link to the first retrieved source for that verse.
  if (keys.length === 0) {
    const source = findSource(sources, chapter, from, to, null);
    return source === -1 ? null : [{ label: base, source }];
  }

  const resolved: Resolved[] = [];
  for (const key of keys) {
    const source = findSource(sources, chapter, from, to, key);
    if (source === -1) return null;
    resolved.push({ label: `${base} ${COMMENTATOR_NAMES[key]}`, source });
  }
  return resolved;
}

function resolveGroup(inner: string, sources: Source[]): Resolved[] | null {
  const all: Resolved[] = [];
  for (const clause of inner.split(/\s*;\s*/)) {
    const resolved = resolveClause(clause, sources);
    if (resolved === null) return null;
    all.push(...resolved);
  }
  return all.length > 0 ? all : null;
}

/** Split `text` into plain runs and citations that resolve to an entry of `sources`. */
export function splitCitations(text: string, sources: Source[]): Segment[] {
  if (sources.length === 0) return [{ type: "text", value: text }];

  const segments: Segment[] = [];
  let last = 0;

  for (const match of text.matchAll(GROUP)) {
    const resolved = resolveGroup(match[1] ?? match[2], sources);
    if (resolved === null) continue;

    const start = match.index ?? 0;
    if (start > last) segments.push({ type: "text", value: text.slice(last, start) });
    resolved.forEach((entry, position) => {
      if (position > 0) segments.push({ type: "text", value: " " });
      segments.push({ type: "cite", label: entry.label, source: entry.source });
    });
    last = start + match[0].length;
  }

  if (last < text.length) segments.push({ type: "text", value: text.slice(last) });
  return segments.length > 0 ? segments : [{ type: "text", value: text }];
}

// A bracketed group, with the one space (not newline) before it so removing it leaves no gap.
const GROUP_WITH_SPACE = /[ \t]?(?:\(([^()]{3,160})\)|\[([^[\]]{3,160})\])/g;

// A citation that is still being written: an opening bracket at the very end of the text whose
// contents so far could still become `2.47`, `2.47-48, Shankara`, `BG2.47`, `2.47, Shankara; 18.66, Ramanuja`.
const UNFINISHED_CITATION =
  /[ \t]?[([]\s*(?:BG?)?\s*\d{0,2}(?:\.\d{0,3})?(?:\s*-\s*\d{0,3})?(?:\s*[,|;][A-Za-z0-9 .&,;|-]*)?\s*$/i;

/**
 * Remove citations from the prose: every bracketed group that is shaped like one
 * (`(2.47, Shankara)`, `(18.17-18, Sivananda)`, `[BG2.47 | Shankara]`, `(2.47; 18.66, Ramanuja)`),
 * whether or not it matches a retrieved source. Groups that are not citations are left alone.
 * The space before a removed citation goes with it, so `work (2.47, Shankara).` reads `work.`
 *
 * While the text is still streaming, pass `unfinished: true` to also drop a citation that has
 * been opened but not closed yet, so it never flashes as half a citation.
 */
export function stripCitations(text: string, options: { unfinished?: boolean } = {}): string {
  let out = text.replace(GROUP_WITH_SPACE, (match: string, round?: string, square?: string) => {
    const inner = round ?? square ?? "";
    return inner.split(/\s*;\s*/).every((clause) => parseClause(clause) !== null) ? "" : match;
  });
  if (options.unfinished) out = out.replace(UNFINISHED_CITATION, "");
  return out;
}
