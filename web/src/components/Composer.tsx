"use client";

import { useRef, useState } from "react";

interface Props {
  onSend: (question: string) => void | Promise<void>;
  onStop: () => void;
  streaming: boolean;
  /** The reader scrolled away from the end while an answer is still arriving. */
  showJump: boolean;
  onJump: () => void;
}

export default function Composer({ onSend, onStop, streaming, showJump, onJump }: Props) {
  const [value, setValue] = useState("");
  const field = useRef<HTMLTextAreaElement>(null);

  const grow = (element: HTMLTextAreaElement) => {
    element.style.height = "auto";
    element.style.height = `${Math.min(element.scrollHeight, 180)}px`;
  };

  const submit = () => {
    if (streaming || !value.trim()) return;
    void onSend(value);
    setValue("");
    if (field.current) field.current.style.height = "auto";
  };

  return (
    <div className="sticky bottom-0 border-t border-rule/70 bg-parchment/95 backdrop-blur-md">
      {showJump && (
        <button
          type="button"
          onClick={onJump}
          className="absolute bottom-full left-1/2 mb-3 min-h-11 -translate-x-1/2 border border-rule bg-surface px-4 text-sm text-ink shadow-sm transition-colors hover:border-gold"
        >
          Jump to latest
        </button>
      )}
      <div className="mx-auto max-w-reading px-4 pt-3 pb-[calc(0.75rem+env(safe-area-inset-bottom))] sm:px-7 sm:pt-5 sm:pb-[calc(1.25rem+env(safe-area-inset-bottom))]">
        <div className="flex items-end gap-3 border-b border-ink/20 pb-3 transition-shadow focus-within:border-gold focus-within:shadow-[0_1px_0_0_var(--gold)] sm:gap-4">
          <textarea
            ref={field}
            rows={1}
            value={value}
            aria-label="Your question"
            placeholder="Ask a question about the Gita"
            onChange={(event) => {
              setValue(event.target.value);
              grow(event.target);
            }}
            onKeyDown={(event) => {
              if (event.key === "Enter" && !event.shiftKey) {
                event.preventDefault();
                submit();
              }
            }}
            className="max-h-44 flex-1 resize-none bg-transparent py-2 font-display text-xl leading-relaxed text-ink placeholder:text-ink-faint focus:outline-none sm:text-2xl"
          />
          {streaming ? (
            <button
              type="button"
              onClick={onStop}
              className="min-h-14 min-w-24 shrink-0 border border-ink px-7 text-lg font-medium text-ink transition-colors hover:bg-ink hover:text-parchment"
            >
              Stop
            </button>
          ) : (
            <button
              type="button"
              onClick={submit}
              disabled={!value.trim()}
              className="min-h-14 min-w-24 shrink-0 bg-ink px-7 text-lg font-semibold text-parchment shadow-sm transition-colors hover:bg-gold-ink focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-gold-ink active:scale-95 disabled:cursor-not-allowed disabled:bg-ink-faint disabled:opacity-60"
            >
              Ask
            </button>
          )}
        </div>
        {/* There is no Shift key on a phone, so the hint is only shown where a keyboard is likely. */}
        <p className="mt-2 text-sm text-ink-faint [@media(pointer:coarse)]:hidden">
          Enter to ask · Shift + Enter for a new line
        </p>
      </div>
    </div>
  );
}
