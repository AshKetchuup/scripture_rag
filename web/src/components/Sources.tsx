"use client";

import { useState } from "react";
import type { Source } from "@/lib/api";

function label(source: Source): string {
  if (source.chapter && source.verse) return `${source.chapter}.${source.verse}`;
  return source.id ?? "—";
}

export default function Sources({ sources }: { sources: Source[] }) {
  const [open, setOpen] = useState<number | null>(null);

  if (sources.length === 0) return null;

  return (
    <div className="mt-6 border-t border-rule/70 pt-4">
      <p className="mb-3 text-[10px] uppercase tracking-widest-xs text-ink-faint">
        Grounded in {sources.length} passage{sources.length === 1 ? "" : "s"}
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
              <span className="font-display text-base text-gold">{label(source)}</span>
              <span className="text-xs text-ink-faint">{source.commentator ?? "unattributed"}</span>
              <span className="ml-auto text-[10px] text-ink-faint/70">
                {source.distance === null ? "lexical" : source.distance.toFixed(3)}
              </span>
            </button>
            {open === index && (
              <p className="animate-fade-rise border-l border-gold-soft py-2 pl-4 text-sm leading-relaxed text-ink-soft">
                {source.text}
              </p>
            )}
          </li>
        ))}
      </ul>
    </div>
  );
}
