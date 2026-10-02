"use client";

import { useRef, useState } from "react";

interface Props {
  onSend: (question: string) => void | Promise<void>;
  disabled?: boolean;
}

export default function Composer({ onSend, disabled }: Props) {
  const [value, setValue] = useState("");
  const field = useRef<HTMLTextAreaElement>(null);

  const grow = (element: HTMLTextAreaElement) => {
    element.style.height = "auto";
    element.style.height = `${Math.min(element.scrollHeight, 180)}px`;
  };

  const submit = () => {
    if (disabled || !value.trim()) return;
    void onSend(value);
    setValue("");
    if (field.current) field.current.style.height = "auto";
  };

  return (
    <div className="sticky bottom-0 border-t border-rule/70 bg-parchment/95 backdrop-blur-md">
      <div className="mx-auto max-w-reading px-4 py-4 pb-[calc(1rem+env(safe-area-inset-bottom))] sm:px-7 sm:py-6">
        <div className="flex items-end gap-3 border-b border-ink/20 pb-3 transition-colors focus-within:border-gold sm:gap-4">
          <textarea
            ref={field}
            rows={1}
            value={value}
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
            className="max-h-44 flex-1 resize-none bg-transparent py-2 font-display text-xl leading-relaxed text-ink placeholder:text-ink-faint/60 focus:outline-none sm:text-2xl"
          />
          <button
            type="button"
            onClick={submit}
            disabled={disabled || !value.trim()}
            className="min-h-11 pb-1 text-sm uppercase tracking-widest-xs text-ink-faint transition-colors hover:text-gold disabled:cursor-not-allowed disabled:opacity-40"
          >
            {disabled ? "…" : "Ask"}
          </button>
        </div>
        <p className="mt-2 text-sm text-ink-faint/70">
          Enter to ask · Shift + Enter for a new line
        </p>
      </div>
    </div>
  );
}
