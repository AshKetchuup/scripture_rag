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

const PERSPECTIVE_COUNTS = [1, 2, 3, 4, 5];

function perspectiveCopy(count: number): string {
  if (count === 1) return "One focused commentator for a direct reading.";
  if (count === 5) return "All five traditions, when the retrieved material allows it.";
  return `${count} distinct commentators for a broader reading.`;
}

export default function Chat({ seed }: { seed?: string }) {
  const [turns, setTurns] = useState<Turn[]>([]);
  const [streaming, setStreaming] = useState(false);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [showSources, setShowSources] = useState(true);
  const [commentatorCount, setCommentatorCount] = useState(3);
  const [preferencesLoaded, setPreferencesLoaded] = useState(false);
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
          { commentatorCount },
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
    [commentatorCount, streaming, turns],
  );

  useEffect(() => {
    const sourcePreference = window.localStorage.getItem("jnana-show-sources");
    if (sourcePreference !== null) setShowSources(sourcePreference === "true");

    const countPreference = Number(window.localStorage.getItem("jnana-commentator-count"));
    if (Number.isInteger(countPreference) && countPreference >= 1 && countPreference <= 5) {
      setCommentatorCount(countPreference);
    }
    setPreferencesLoaded(true);
  }, []);

  useEffect(() => {
    if (preferencesLoaded && seed && !seeded.current) {
      seeded.current = true;
      void send(seed);
    }
  }, [preferencesLoaded, seed, send]);

  useEffect(() => {
    bottom.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [turns]);

  const updateSourcesVisibility = (next: boolean) => {
    setShowSources(next);
    window.localStorage.setItem("jnana-show-sources", String(next));
  };

  const updateCommentatorCount = (next: number) => {
    setCommentatorCount(next);
    window.localStorage.setItem("jnana-commentator-count", String(next));
  };

  const newConversation = () => {
    if (streaming) return;
    setTurns([]);
    setSettingsOpen(false);
  };

  return (
    <div className="flex min-h-[calc(100vh-5rem)] flex-col">
      <div className="flex-1 px-4 pb-44 pt-8 sm:px-8 sm:pt-12">
        <div className="mx-auto max-w-reading">
          <div className="mb-8 flex items-start justify-between gap-4 border-b border-rule/70 pb-5 sm:mb-10">
            <div>
              <p className="font-display text-3xl leading-none text-ink sm:text-4xl">Jñāna</p>
              <p className="mt-2 text-sm text-ink-faint sm:text-base">A grounded guide through the Gītā</p>
            </div>
            <div className="flex shrink-0 items-center gap-2">
              <button
                type="button"
                onClick={newConversation}
                disabled={streaming || turns.length === 0}
                className="min-h-11 border-b border-transparent px-2 text-sm uppercase tracking-widest-xs text-ink-faint transition-colors hover:border-rule hover:text-ink disabled:cursor-not-allowed disabled:opacity-40"
              >
                New
              </button>
              <button
                type="button"
                onClick={() => setSettingsOpen((open) => !open)}
                aria-expanded={settingsOpen}
                className="min-h-11 border-b border-gold px-2 font-display text-xl text-ink transition-colors hover:text-gold"
              >
                Tune
              </button>
            </div>
          </div>

          {settingsOpen && (
            <section className="animate-fade-rise mb-8 border border-rule bg-surface p-5 sm:mb-10 sm:p-7" aria-label="Jnana settings">
              <div>
                <p className="text-sm uppercase tracking-widest-xs text-ink-faint">Reading mode</p>
                <h2 className="mt-3 font-display text-3xl font-light text-ink">Choose your perspectives</h2>
                <p className="mt-3 text-base leading-relaxed text-ink-soft">
                  Jñāna selects one relevant passage from each commentator, where the query and corpus allow it.
                </p>
              </div>

              <div className="mt-6 grid grid-cols-5 gap-2" role="group" aria-label="Number of commentators">
                {PERSPECTIVE_COUNTS.map((count) => (
                  <button
                    key={count}
                    type="button"
                    onClick={() => updateCommentatorCount(count)}
                    aria-pressed={commentatorCount === count}
                    className={`min-h-12 border font-display text-2xl transition-colors ${
                      commentatorCount === count
                        ? "border-gold bg-gold text-parchment"
                        : "border-rule bg-parchment text-ink hover:border-gold hover:text-gold"
                    }`}
                  >
                    {count}
                  </button>
                ))}
              </div>
              <p className="mt-3 text-base leading-relaxed text-ink-soft">{perspectiveCopy(commentatorCount)}</p>

              <button
                type="button"
                onClick={() => updateSourcesVisibility(!showSources)}
                aria-pressed={showSources}
                className="mt-7 flex min-h-14 w-full items-center justify-between gap-5 border-t border-rule pt-5 text-left"
              >
                <span>
                  <span className="block font-display text-2xl text-ink">Retrieved passages</span>
                  <span className="mt-1 block text-sm leading-relaxed text-ink-faint sm:text-base">
                    Show the verses and commentaries beneath each answer.
                  </span>
                </span>
                <span className={`shrink-0 border px-3 py-1 text-sm uppercase tracking-widest-xs ${showSources ? "border-gold text-gold" : "border-rule text-ink-faint"}`}>
                  {showSources ? "Shown" : "Hidden"}
                </span>
              </button>
              <p className="mt-5 text-sm leading-relaxed text-ink-faint">These choices are saved on this device and apply to your next question.</p>
            </section>
          )}

          {turns.length === 0 && (
            <div className="animate-fade-rise text-center">
              <p className="diamond font-display text-4xl font-light leading-tight text-ink sm:text-5xl">
                Ask, and the verse will answer.
              </p>
              <p className="mx-auto mt-5 max-w-reading text-base leading-relaxed text-ink-faint sm:text-lg">
                Start with a question. Jñāna will bring together {commentatorCount} perspective{commentatorCount === 1 ? "" : "s"} and cite the passages it uses.
              </p>
              <ul className="mt-8 space-y-2 text-left sm:mt-10 sm:space-y-3">
                {OPENERS.map((opener) => (
                  <li key={opener}>
                    <button
                      type="button"
                      onClick={() => void send(opener)}
                      className="min-h-14 w-full border-b border-rule/70 py-3 text-left font-display text-xl leading-snug text-ink-soft transition-colors hover:text-gold sm:text-2xl"
                    >
                      {opener}
                    </button>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {turns.map((turn, index) => (
            <article key={index} className="animate-fade-rise mb-10 sm:mb-12">
              {turn.role === "user" ? (
                <>
                  <p className="mb-2 text-sm uppercase tracking-widest-xs text-ink-faint">Asked</p>
                  <p className="border-l-2 border-gold-soft pl-4 font-display text-2xl leading-relaxed text-ink sm:pl-5 sm:text-3xl">
                    {turn.content}
                  </p>
                </>
              ) : (
                <>
                  <p className="mb-3 text-sm uppercase tracking-widest-xs text-ink-faint">Jñāna</p>
                  {turn.content && (
                    <div className="whitespace-pre-wrap text-[17px] leading-[1.95] text-ink-soft sm:text-lg">
                      {turn.content}
                    </div>
                  )}
                  {!turn.content && !turn.error && (
                    <p className="animate-pulse-soft font-display text-xl text-ink-faint">
                      {turn.sources ? "Composing a grounded answer…" : `Gathering ${commentatorCount} perspective${commentatorCount === 1 ? "" : "s"}…`}
                    </p>
                  )}
                  {turn.error && (
                    <div className="mt-2 border-l-2 border-gold pl-4">
                      <p className="text-base leading-relaxed text-ink-soft">
                        No answer could be composed — the retrieved passages are still available in this conversation.
                      </p>
                      <p className="mt-1 text-sm leading-relaxed text-ink-faint">{turn.error}</p>
                    </div>
                  )}
                  {showSources && turn.sources && <Sources sources={turn.sources} />}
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
