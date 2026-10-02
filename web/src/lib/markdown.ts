/**
 * Prepare a half-streamed answer for the Markdown parser.
 *
 * While tokens arrive, `**Act fully, and let` has an opening marker and no closing one.
 * A parser prints those asterisks literally until the closer shows up, so the bold would
 * flash on and off. This closes whatever is still open at the end of the text, and drops a
 * marker that has no content after it yet, so the text renders the way it will when done.
 *
 * Only `*` and `**` are handled (what the model writes). Everything else is left to the parser.
 */

type Marker = "**" | "*";

const isSpace = (ch: string | undefined): boolean => ch === undefined || /\s/.test(ch);

export function closeOpenEmphasis(text: string): string {
  const open: { marker: Marker; at: number; end: number }[] = [];
  let strayTail: number | null = null; // start of an unmatched marker at the very end of the text

  let i = 0;
  while (i < text.length) {
    const ch = text[i];
    if (ch === "\\") {
      i += 2; // escaped character, never a marker
      continue;
    }
    if (ch !== "*") {
      i += 1;
      continue;
    }

    let runEnd = i;
    while (text[runEnd] === "*") runEnd += 1;
    const lineStart = text.slice(text.lastIndexOf("\n", i - 1) + 1, i).trim() === "";

    // A lone `*` opening a line before a space is a list bullet, not emphasis.
    if (runEnd - i === 1 && lineStart && (text[runEnd] === " " || text[runEnd] === "\t")) {
      i = runEnd;
      continue;
    }

    let at = i;
    while (at < runEnd) {
      const marker: Marker = runEnd - at >= 2 ? "**" : "*";
      const end = at + marker.length;
      const canClose = at > 0 && !isSpace(text[at - 1]);
      const canOpen = !isSpace(text[end]);
      const top = open[open.length - 1];

      if (top && top.marker === marker && canClose) {
        open.pop();
      } else if (canOpen) {
        open.push({ marker, at, end });
      } else if (end === text.length) {
        strayTail = at; // e.g. the first half of a `**` closer, or an opener with nothing after it
      }
      at = end;
    }
    i = runEnd;
  }

  let result = text;
  if (strayTail !== null) result = result.slice(0, strayTail);

  // A marker with nothing after it yet (`... and **`) is cut rather than closed.
  while (open.length > 0) {
    const top = open[open.length - 1];
    if (top.at >= result.length || result.slice(top.end).trim() !== "") break;
    result = result.slice(0, top.at);
    open.pop();
  }

  if (open.length === 0) return result;

  // Closers must hug the last word; a marker after a space would not close anything.
  const body = result.trimEnd();
  const trailing = result.slice(body.length);
  const closers = open
    .map((entry) => entry.marker)
    .reverse()
    .join("");
  return body + closers + trailing;
}
