"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { streamChat, type ChatMessage, type Source } from "@/lib/api";
import Sources from "./Sources";
import Composer from "./Composer";

interface Turn extends ChatMessage {
  sources?: Source[];
  error?: string;
}

const OPENERS = [
  "What does the Gita say about doing your duty without attachment to the results?",
  "How does Krishna describe a person of steady wisdom?",
  "Why does Arjuna set down his bow?",
];

export default function Chat({ seed }: { seed?: string }) {
  const [turns, setTurns] = useState<Turn[]>([]);
  const [streaming, setStreaming] = useState(false);
  const bottom = useRef<HTMLDivElement>(null);
  const seeded = useRef(false);

  const send = useCallback(
    async (question: string) => {
      const trimmed = question.trim();
      if (!trimmed || streaming) return;

      const history: Turn[] = [...turns, { role: "user", content: trimmed }];
      setTurns([...history, { role: "assistant", content: "" }]);
      setStreaming(true);

      const patchAnswer = (patch: (turn: Turn) => Turn) =>
        setTurns((current) =>
          current.map((turn, index) => (index === current.length - 1 ? patch(turn) : turn)),
        );

      try {
        await streamChat(
          history.map(({ role, content }) => ({ role, content })),
          {
            onSources: (sources) => patchAnswer((turn) => ({ ...turn, sources })),
            onToken: (text) => patchAnswer((turn) => ({ ...turn, content: turn.content + text })),
            onError: (message) => patchAnswer((turn) => ({ ...turn, error: message })),
          },
        );
      } catch (exception) {
        const message = exception instanceof Error ? exception.message : String(exception);
        patchAnswer((turn) => ({ ...turn, error: `Could not reach the backend — ${message}` }));
      } finally {
        setStreaming(false);
      }
    },
    [streaming, turns],
  );

  useEffect(() => {
    if (seed && !seeded.current) {
      seeded.current = true;
      void send(seed);
    }
  }, [seed, send]);

  useEffect(() => {
    bottom.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [turns]);

  return (
    <div className="flex min-h-[calc(100vh-4rem)] flex-col">
      <div className="flex-1 px-6 pb-40 pt-16">
        <div className="mx-auto max-w-reading">
          {turns.length === 0 && (
            <div className="animate-fade-rise text-center">
              <p className="diamond font-display text-3xl font-light leading-snug text-ink sm:text-4xl">
                Ask, and the verse will answer.
              </p>
              <p className="mt-4 text-sm leading-relaxed text-ink-faint">
                Every reply is drawn from the Gītā itself and shown with the passages it rests on.
              </p>
              <ul className="mt-10 space-y-3 text-left">
                {OPENERS.map((opener) => (
                  <li key={opener}>
                    <button
                      type="button"
                      onClick={() => void send(opener)}
                      className="w-full border-b border-rule/70 pb-3 text-left font-display text-lg text-ink-soft transition-colors hover:text-gold"
                    >
                      {opener}
                    </button>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {turns.map((turn, index) => (
            <article key={index} className="animate-fade-rise mb-12">
              {turn.role === "user" ? (
                <>
                  <p className="mb-2 text-[10px] uppercase tracking-widest-xs text-ink-faint">Asked</p>
                  <p className="border-l-2 border-gold-soft pl-4 font-display text-xl leading-relaxed text-ink">
                    {turn.content}
                  </p>
                </>
              ) : (
                <>
                  <p className="mb-3 text-[10px] uppercase tracking-widest-xs text-ink-faint">Jñāna</p>
                  {turn.content && (
                    <div className="whitespace-pre-wrap text-[15px] leading-[1.9] text-ink-soft">
                      {turn.content}
                    </div>
                  )}
                  {!turn.content && !turn.error && (
                    <p className="animate-pulse-soft font-display text-lg text-ink-faint">
                      {turn.sources ? "Composing…" : "Searching the verses…"}
                    </p>
                  )}
                  {turn.error && (
                    <div className="mt-2 border-l-2 border-gold pl-4">
                      <p className="text-sm leading-relaxed text-ink-soft">
                        No answer could be composed — the verses below are what was found.
                      </p>
                      <p className="mt-1 text-xs leading-relaxed text-ink-faint">{turn.error}</p>
                    </div>
                  )}
                  {turn.sources && <Sources sources={turn.sources} />}
                </>
              )}
            </article>
          ))}
          <div ref={bottom} />
        </div>
      </div>

      <Composer onSend={send} disabled={streaming} />
    </div>
  );
}
