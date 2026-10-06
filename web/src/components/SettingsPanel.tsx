"use client";

import { useId } from "react";

const COMMENTATOR_COUNTS = [1, 2, 3, 4, 5];

function commentatorCopy(count: number): string {
  if (count === 1) return "Passages come from one commentator.";
  if (count === 5) return "Passages come from all five commentators when the results include them.";
  return `Passages come from up to ${count} different commentators.`;
}

interface ToggleProps {
  title: string;
  description: string;
  /** Extra line shown only when it applies. */
  note?: string;
  checked: boolean;
  onChange: (next: boolean) => void;
}

function ToggleRow({ title, description, note, checked, onChange }: ToggleProps) {
  const id = useId();
  return (
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      aria-labelledby={`${id}-title`}
      aria-describedby={note ? `${id}-description ${id}-note` : `${id}-description`}
      onClick={() => onChange(!checked)}
      className="flex min-h-14 w-full items-center justify-between gap-5 py-5 text-left"
    >
      <span>
        <span id={`${id}-title`} className="block font-display text-2xl text-ink">
          {title}
        </span>
        <span id={`${id}-description`} className="mt-1 block text-sm leading-relaxed text-ink-faint sm:text-base">
          {description}
        </span>
        {note && (
          <span id={`${id}-note`} className="mt-1 block text-sm leading-relaxed text-ink-soft sm:text-base">
            {note}
          </span>
        )}
      </span>
      {/* The word and the knob position carry the state, not colour alone. */}
      <span aria-hidden className="flex shrink-0 items-center gap-3">
        <span className="w-7 text-right text-sm tabular-nums text-ink-soft">{checked ? "On" : "Off"}</span>
        <span
          className={`relative block h-6 w-11 border transition-colors ${
            checked ? "border-gold-ink bg-gold-ink" : "border-ink-faint bg-parchment"
          }`}
        >
          <span
            className={`absolute left-[3px] top-[3px] size-4 transition-transform duration-150 ${
              checked ? "translate-x-5 bg-parchment" : "bg-ink-faint"
            }`}
          />
        </span>
      </span>
    </button>
  );
}

interface Props {
  commentatorCount: number;
  onCommentatorCount: (next: number) => void;
  showSources: boolean;
  onShowSources: (next: boolean) => void;
  inlineCitations: boolean;
  onInlineCitations: (next: boolean) => void;
}

export default function SettingsPanel({
  commentatorCount,
  onCommentatorCount,
  showSources,
  onShowSources,
  inlineCitations,
  onInlineCitations,
}: Props) {
  return (
    <section
      id="settings-panel"
      aria-label="Settings"
      className="animate-fade-rise mb-8 border border-rule bg-surface p-5 sm:mb-10 sm:p-7"
    >
      <h2 className="font-display text-3xl font-light text-ink">Commentators</h2>

      <div className="mt-5 grid grid-cols-5 gap-2" role="group" aria-label="Number of commentators">
        {COMMENTATOR_COUNTS.map((count) => (
          <button
            key={count}
            type="button"
            onClick={() => onCommentatorCount(count)}
            aria-pressed={commentatorCount === count}
            className={`min-h-12 border font-display text-2xl transition-colors ${
              commentatorCount === count
                ? "border-gold-ink bg-gold-ink text-parchment"
                : "border-rule bg-parchment text-ink hover:border-gold hover:text-gold-ink"
            }`}
          >
            {count}
          </button>
        ))}
      </div>
      <p className="mt-3 text-base leading-relaxed text-ink-soft">{commentatorCopy(commentatorCount)}</p>

      <div className="mt-7 divide-y divide-rule border-t border-rule">
        <ToggleRow
          title="Sources below the answer"
          description="List the verses and commentaries under each answer."
          checked={showSources}
          onChange={onShowSources}
        />
        <ToggleRow
          title="Citations in the text"
          description="Show (2.47, Shankara) inside the answer and link it to its source."
          note={inlineCitations && !showSources ? "Sources are off, so citations show as plain text." : undefined}
          checked={inlineCitations}
          onChange={onInlineCitations}
        />
      </div>
    </section>
  );
}
