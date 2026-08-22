"use client";

import { forwardRef, useEffect, useImperativeHandle, useRef, useState } from "react";
import { streamChat, type ChatMessage } from "@/lib/api";

export interface JnanaPanelHandle {
  ask: (question: string) => void;
}

interface Turn extends ChatMessage {
  error?: string;
}

/**
 * A compact Jñāna docked beside the lesson. The lesson's context is prepended
 * to the first question of the conversation so answers stay on the passage
 * the learner is reading.
 */
const JnanaPanel = forwardRef<JnanaPanelHandle, { ready: boolean; context: string }>(
  function JnanaPanel({ ready, context }, ref) {
    const [turns, setTurns] = useState<Turn[]>([]);
    const [value, setValue] = useState("");
    const [streaming, setStreaming] = useState(false);
    const bottom = useRef<HTMLDivElement>(null);

    const send = async (question: string) => {
      const trimmed = question.trim();
      if (!trimmed || streaming || !ready) return;

      const history: Turn[] = [...turns, { role: "user", content: trimmed }];
      setTurns([...history, { role: "assistant", content: "" }]);
      setStreaming(true);

      const patch = (fn: (turn: Turn) => Turn) =>
        setTurns((current) => current.map((turn, i) => (i === current.length - 1 ? fn(turn) : turn)));

      const outgoing = history.map(({ role, content }, index) =>
        index === 0 && role === "user" ? { role, content: `${context}\n\n${content}` } : { role, content },
      );

      try {
        await streamChat(outgoing, { commentatorCount: 2 }, {
          onToken: (text) => patch((turn) => ({ ...turn, content: turn.content + text })),
          onError: (message) => patch((turn) => ({ ...turn, error: message })),
        });
      } catch (exception) {
        const message = exception instanceof Error ? exception.message : String(exception);
        patch((turn) => ({ ...turn, error: message }));
      } finally {
        setStreaming(false);
      }
    };

    useImperativeHandle(ref, () => ({ ask: (question: string) => void send(question) }));

    useEffect(() => {
      bottom.current?.scrollIntoView({ behavior: "smooth", block: "end" });
    }, [turns]);

    return (
      <aside className="flex max-h-[calc(100vh-5rem)] flex-col border-t border-rule/70 bg-surface/70 lg:sticky lg:top-20 lg:border-l lg:border-t-0">
        <div className="border-b border-rule/70 px-6 py-5">
          <p className="text-xs uppercase tracking-widest-xs text-ink-faint">Your companion</p>
          <p className="mt-1 font-display text-2xl text-ink">Jñāna</p>
        </div>

        <div className="flex-1 overflow-y-auto px-6 py-5">
          {!ready && (
            <p className="text-sm leading-relaxed text-ink-faint">
              Jñāna is still studying this text. For now, its answers are grounded in the Bhagavad Gītā alone.
            </p>
          )}
          {ready && turns.length === 0 && (
            <p className="text-sm leading-relaxed text-ink-faint">
              Ask about the slide you are reading. Every answer cites chapter, verse, and commentator.
            </p>
          )}
          {turns.map((turn, index) => (
            <div key={index} className="animate-fade-rise mb-5">
              {turn.role === "user" ? (
                <p className="border-l-2 border-gold-soft pl-3 font-display text-lg leading-snug text-ink">
                  {turn.content}
                </p>
              ) : (
                <>
                  {turn.content && (
                    <p className="whitespace-pre-wrap text-sm leading-[1.85] text-ink-soft">{turn.content}</p>
                  )}
                  {!turn.content && !turn.error && (
                    <p className="animate-pulse-soft font-display text-lg text-ink-faint">Consulting the verses…</p>
                  )}
                  {turn.error && (
                    <p className="text-sm leading-relaxed text-ink-faint">
                      Jñāna could not answer just now. {turn.error}
                    </p>
                  )}
                </>
              )}
            </div>
          ))}
          <div ref={bottom} />
        </div>

        {ready && (
          <div className="border-t border-rule/70 px-6 py-4">
            <div className="flex items-end gap-3 border-b border-ink/20 pb-2 transition-colors focus-within:border-gold">
              <textarea
                rows={1}
                value={value}
                placeholder="Ask about this slide…"
                onChange={(event) => setValue(event.target.value)}
                onKeyDown={(event) => {
                  if (event.key === "Enter" && !event.shiftKey) {
                    event.preventDefault();
                    void send(value);
                    setValue("");
                  }
                }}
                className="max-h-28 flex-1 resize-none bg-transparent py-1 font-display text-lg leading-relaxed text-ink placeholder:text-ink-faint/60 focus:outline-none"
              />
              <button
                type="button"
                onClick={() => {
                  void send(value);
                  setValue("");
                }}
                disabled={streaming || !value.trim()}
                className="pb-1 text-xs uppercase tracking-widest-xs text-ink-faint transition-colors hover:text-gold disabled:cursor-not-allowed disabled:opacity-40"
              >
                {streaming ? "…" : "Ask"}
              </button>
            </div>
          </div>
        )}
      </aside>
    );
  },
);

export default JnanaPanel;
