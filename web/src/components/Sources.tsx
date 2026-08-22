"use client";

import { useState } from "react";
import type { Source } from "@/lib/api";

const COMMENTATOR_NAMES: Record<string, string> = {
  raman: "Ramanuja",
  sankar: "Shankara",
  prabhu: "Prabhupada",
  abhinav: "Abhinavagupta",
  siva: "Sivananda",
};

function label(source: Source): string {
  if (source.chapter && source.verse) return `${source.chapter}.${source.verse}`;
  return source.id ?? "·";
}

function commentatorName(source: Source): string {
  if (!source.commentator) return "Unattributed";
  return COMMENTATOR_NAMES[source.commentator] ?? source.commentator;
}

/** Chunks open with their own id/chapter/verse on separate lines; the header above already says that. */
function body(source: Source): string {
  const skip = new Set(
    [source.id, source.chapter, source.verse].filter((field) => field !== null).map(String),
  );
  const lines = source.text.split("\n");
  let start = 0;
  while (start < lines.length && skip.has(lines[start].trim())) start += 1;
  return lines.slice(start).join("\n").trim();
}

export default function Sources({ sources }: { sources: Source[] }) {
  const [open, setOpen] = useState<number | null>(null);

  if (sources.length === 0) return null;

  return (
    <div className="mt-8 border-t border-rule/70 pt-5">
      <p className="mb-4 text-sm uppercase tracking-widest-xs text-ink-faint">
        {sources.length} perspective{sources.length === 1 ? "" : "s"} consulted
      </p>
      <ul className="space-y-1">
        {sources.map((source, index) => (
          <li key={`${source.id}-${source.commentator}-${index}`}>
            <button
              type="button"
              onClick={() => setOpen(open === index ? null : index)}
              className="flex w-full items-baseline gap-3 py-1 text-left transition-colors hover:text-ink"
              aria-expanded={open === index}
            >
              <span className="font-display text-xl text-gold">{label(source)}</span>
              <span className="text-sm text-ink-faint">{commentatorName(source)}</span>
              <span className="ml-auto text-sm text-ink-faint/70">{open === index ? "Close" : "Read"}</span>
            </button>
            {open === index && (
              <p className="animate-fade-rise max-h-80 overflow-y-auto whitespace-pre-line border-l border-gold-soft py-3 pl-5 text-base leading-relaxed text-ink-soft">
                {body(source)}
              </p>
            )}
          </li>
        ))}
      </ul>
    </div>
  );
}
