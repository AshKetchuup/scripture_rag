"use client";

import { memo, useCallback, useState } from "react";
import type { Source } from "@/lib/api";
import Answer, { type CitationMode } from "./Answer";
import Sources, { type Reveal } from "./Sources";

interface Props {
  content: string;
  sources?: Source[];
  error?: string;
  stopped?: boolean;
  /** This is the reply being written right now. */
  streaming: boolean;
  /** The list of sources under the answer. */
  showSources: boolean;
  /** Citations inside the answer text. */
  inlineCitations: boolean;
}

/** One answer and the sources under it. Owns which source is open, so a citation in the text can open it. */
function Reply({ content, sources, error, stopped, streaming, showSources, inlineCitations }: Props) {
  const [open, setOpen] = useState<number | null>(null);
  const [reveal, setReveal] = useState<Reveal | null>(null);

  const toggle = useCallback((index: number) => setOpen((current) => (current === index ? null : index)), []);
  const cite = useCallback((index: number) => {
    setOpen(index);
    setReveal((current) => ({ index, nonce: (current?.nonce ?? 0) + 1 }));
  }, []);

  const visibleSources = showSources ? sources : undefined;
  // Citations in the text can only open something if the list below is shown.
  const citations: CitationMode = !inlineCitations ? "hidden" : visibleSources ? "links" : "plain";

  return (
    <>
      <p className="sr-only">Answer</p>
      {content && (
        <Answer
          text={content}
          streaming={streaming}
          citations={citations}
          sources={visibleSources}
          onCite={cite}
        />
      )}
      {!content && !error && !stopped && (
        <p className="animate-pulse-soft font-display text-xl text-ink-faint">
          {sources ? "Writing the answer…" : "Searching the commentaries…"}
        </p>
      )}
      {error && (
        <div className="mt-2 border-l-2 border-gold pl-4">
          <p className="text-base leading-relaxed text-ink-soft">
            Could not generate an answer.
            {visibleSources && visibleSources.length > 0 ? " The passages found are listed below." : ""}
          </p>
          <p className="mt-1 text-sm leading-relaxed text-ink-faint">{error}</p>
        </div>
      )}
      {stopped && <p className="mt-3 text-sm text-ink-faint">Stopped.</p>}
      {/* The end of the text being written: the page follows this, not the sources below it. */}
      {streaming && <div data-stream-end aria-hidden />}
      {visibleSources && <Sources sources={visibleSources} open={open} onToggle={toggle} reveal={reveal} />}
    </>
  );
}

// Older replies receive identical props while a new one streams, so they skip re-rendering.
export default memo(Reply);
