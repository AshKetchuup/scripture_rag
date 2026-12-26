"use client";

import { useEffect, useId, useMemo, useRef } from "react";
import type { Source } from "@/lib/api";
import { COMMENTATOR_NAMES } from "@/lib/citations";
import { placeHref } from "@/lib/graph";
import { splitPassage } from "@/lib/passage";

/** Set when a citation in the answer is activated: open that card, focus it, scroll to it. */
export interface Reveal {
  index: number;
  nonce: number;
}

interface Props {
  sources: Source[];
  open: number | null;
  onToggle: (index: number) => void;
  reveal: Reveal | null;
}

function label(source: Source): string {
  if (source.chapter && source.verse) return `${source.chapter}.${source.verse}`;
  return source.id ?? "Passage";
}

function commentatorName(source: Source): string {
  if (!source.commentator) return "Unattributed";
  return COMMENTATOR_NAMES[source.commentator] ?? source.commentator;
}

/** Why the graph brought this source, as a link to that place in the graph. */
function Via({ via }: { via: Source["via"] }) {
  if (!via) return null;
  const verse = via.kind === "link" ? via.verse.replace(/^BG/, "") : "";
  const href = via.kind === "topic" ? placeHref({ topic: via.id }) : placeHref({ view: "verses", verse });
  const names = via.kind === "link" ? via.by.map((key) => COMMENTATOR_NAMES[key] ?? key).join(" and ") : "";
  return (
    // A new tab, because leaving the page would lose the conversation.
    <a
      href={href}
      target="_blank"
      rel="noreferrer"
      className="mx-4 mb-3 inline-block text-sm text-gold-ink underline decoration-gold-soft underline-offset-4 hover:decoration-gold"
    >
      {via.kind === "topic" ? `Found through the topic ${via.label}` : `Linked with ${verse} by ${names}`}
    </a>
  );
}

export default function Sources({ sources, open, onToggle, reveal }: Props) {
  const base = useId();
  const cards = useRef<(HTMLLIElement | null)[]>([]);
  const passages = useMemo(() => sources.map(splitPassage), [sources]);

  useEffect(() => {
    if (!reveal) return;
    const card = cards.current[reveal.index];
    if (!card) return;
    card.querySelector("button")?.focus({ preventScroll: true });
    // `nearest` moves the page as little as possible. The scroll-padding on <html> (globals.css)
    // keeps the card clear of the sticky header on top and the composer underneath.
    card.scrollIntoView({ block: "nearest" });
  }, [reveal]);

  if (sources.length === 0) return null;

  return (
    <div className="mt-8 border-t border-rule/70 pt-5">
      <p className="mb-4 text-sm uppercase tracking-widest-xs text-ink-faint">
        Sources ({sources.length})
      </p>
      <ul className="space-y-3">
        {sources.map((source, index) => {
          const isOpen = open === index;
          const { sanskrit, commentary } = passages[index];
          const bodyId = `${base}-${index}`;

          return (
            <li
              key={`${source.id}-${source.commentator}-${index}`}
              ref={(element) => {
                cards.current[index] = element;
              }}
              className={`scroll-my-4 border transition-colors ${
                isOpen ? "border-gold bg-surface" : "border-rule bg-surface/50"
              }`}
            >
              <button
                type="button"
                onClick={() => onToggle(index)}
                aria-expanded={isOpen}
                aria-controls={bodyId}
                className="flex min-h-11 w-full items-baseline gap-3 px-4 pt-3 text-left"
              >
                <span className="font-display text-2xl leading-none text-gold-ink">{label(source)}</span>
                <span className="text-sm text-ink-soft">{commentatorName(source)}</span>
                <span className="ml-auto text-sm text-ink-faint">{isOpen ? "Show less" : "Show more"}</span>
              </button>
              <div id={bodyId} className="px-4 pb-4 pt-2">
                {isOpen && sanskrit && (
                  <p className="mb-3 whitespace-pre-line font-display text-lg italic leading-snug text-ink">
                    {sanskrit}
                  </p>
                )}
                <p
                  className={`whitespace-pre-line text-base leading-relaxed text-ink-soft ${
                    isOpen ? "max-h-96 overflow-y-auto" : "line-clamp-3"
                  }`}
                >
                  {commentary}
                </p>
              </div>
              <Via via={source.via} />
            </li>
          );
        })}
      </ul>
    </div>
  );
}
