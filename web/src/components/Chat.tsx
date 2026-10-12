"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { TextPacer } from "@/lib/pacer";
import { streamChat, type ChatMessage, type Source } from "@/lib/api";
import Reply from "./Reply";
import Composer from "./Composer";
import { HEADER_ACTIONS_ID } from "./Header";

interface Turn extends ChatMessage {
  sources?: Source[];
  error?: string;
  /** The reader pressed Stop. Whatever had arrived is kept. */
  stopped?: boolean;
}

/**
 * Follow a streaming answer only while the reader is within this many pixels of where the page
 * pins its newest text. Small on purpose: every token re-pins the page, so a larger value makes
 * the first mouse-wheel notch (about 100px) snap back and the reader cannot scroll away.
 */
const FOLLOW_THRESHOLD = 48;

// Reply renders this marker after the text being written. The sources sit BELOW it, so following
// the end of the document would keep the new text off screen and show the source cards instead.
const streamEnd = () => document.querySelector("[data-stream-end]");

/**
 * Is the reader where the page pins the newest text? scrollToLatest() puts it `scroll-padding-
 * bottom` above the bottom of the window, so measure from there. Scrolling up, or down past it
 * (into the sources, or by opening a citation), is leaving the stream, not following it.
 */
function followingLatest(): boolean {
  const marker = streamEnd();
  if (!marker) {
    return document.documentElement.scrollHeight - (window.scrollY + window.innerHeight) < FOLLOW_THRESHOLD;
  }
  const padding = parseFloat(getComputedStyle(document.documentElement).scrollPaddingBottom) || 0;
  const top = marker.getBoundingClientRect().top;
  return top >= 0 && top - (window.innerHeight - padding) < FOLLOW_THRESHOLD;
}

/** Bring the newest text into view. scroll-padding on <html> keeps it above the composer. */
function scrollToLatest(): void {
  streamEnd()?.scrollIntoView({ block: "end" });
}

const OPENERS = [
  "What does the Gita say about doing your duty without attachment to the results?",
  "How does Krishna describe a person of steady wisdom?",
  "Why does Arjuna set down his bow?",
];

const MIN_ANSWER_WORDS = 50;
const MAX_ANSWER_WORDS = 200;
const DEFAULT_ANSWER_WORDS = 150;

const COMMENTATOR_COUNTS = [1, 2, 3, 4, 5];

function commentators(count: number): string {
  return `${count} commentator${count === 1 ? "" : "s"}`;
}

function commentatorCopy(count: number): string {
  if (count === 1) return "Passages come from one commentator.";
  if (count === 5) return "Passages come from all five commentators when the results include them.";
  return `Passages come from up to ${count} different commentators.`;
}

export default function Chat({ seed }: { seed?: string }) {
  const [turns, setTurns] = useState<Turn[]>([]);
  const [streaming, setStreaming] = useState(false);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [showSources, setShowSources] = useState(true);
  const [commentatorCount, setCommentatorCount] = useState(3);
  const [answerWords, setAnswerWords] = useState(DEFAULT_ANSWER_WORDS);
  const [preferencesLoaded, setPreferencesLoaded] = useState(false);
  const [actionsHost, setActionsHost] = useState<HTMLElement | null>(null);
  const [awayFromEnd, setAwayFromEnd] = useState(false);
  const seeded = useRef(false);
  const follow = useRef(true); // keep the newest text in view as it arrives
  const abort = useRef<AbortController | null>(null);
  // Tokens arrive in bursts. They collect in the pacer, and a frame loop reveals them at a
  // steady rate so the answer appears at a readable pace.
  const pacer = useRef(new TextPacer());
  const tokenFrame = useRef<number | null>(null);
  const drainWaiters = useRef<(() => void)[]>([]);

  const patchAnswer = useCallback(
    (patch: (turn: Turn) => Turn) =>
      setTurns((current) =>
        current.map((turn, index) => (index === current.length - 1 ? patch(turn) : turn)),
      ),
    [],
  );

  const settleDrain = () => {
    drainWaiters.current.forEach((resolve) => resolve());
    drainWaiters.current = [];
  };

  const revealFrame = useCallback(
    (now: number) => {
      tokenFrame.current = null;
      const text = pacer.current.tick(now);
      if (text) patchAnswer((turn) => ({ ...turn, content: turn.content + text }));
      if (pacer.current.pending > 0) {
        tokenFrame.current = requestAnimationFrame(revealFrame);
      } else {
        settleDrain();
      }
    },
    [patchAnswer],
  );

  const queueToken = useCallback(
    (text: string) => {
      pacer.current.push(text);
      tokenFrame.current ??= requestAnimationFrame(revealFrame);
    },
    [revealFrame],
  );

  /** Resolves once everything received so far has been revealed (or discarded by Stop). */
  const drainTokens = useCallback(
    () =>
      pacer.current.pending === 0
        ? Promise.resolve()
        : new Promise<void>((resolve) => drainWaiters.current.push(resolve)),
    [],
  );

  const discardTokens = useCallback(() => {
    pacer.current.clear();
    if (tokenFrame.current !== null) {
      cancelAnimationFrame(tokenFrame.current);
      tokenFrame.current = null;
    }
    settleDrain();
  }, []);

  useEffect(
    () => () => {
      if (tokenFrame.current !== null) cancelAnimationFrame(tokenFrame.current);
      abort.current?.abort();
    },
    [],
  );

  const send = useCallback(
    async (question: string) => {
      const trimmed = question.trim();
      if (!trimmed || streaming) return;

      const history: Turn[] = [...turns, { role: "user", content: trimmed }];
      const controller = new AbortController();
      abort.current = controller;
      follow.current = true; // asking always brings you to the new answer
      setAwayFromEnd(false);
      setTurns([...history, { role: "assistant", content: "" }]);
      setStreaming(true);

      try {
        await streamChat(
          history.map(({ role, content }) => ({ role, content })),
          { commentatorCount, answerWords },
          {
            onSources: (sources) => patchAnswer((turn) => ({ ...turn, sources })),
            onToken: queueToken,
            onError: (message) => patchAnswer((turn) => ({ ...turn, error: message })),
          },
          controller.signal,
        );
      } catch (exception) {
        if (controller.signal.aborted) {
          patchAnswer((turn) => ({ ...turn, stopped: true }));
        } else {
          console.error("Chat request failed", exception);
          patchAnswer((turn) => ({
            ...turn,
            error: "Can't reach the server. Check your connection and try again.",
          }));
        }
      } finally {
        if (controller.signal.aborted) discardTokens();
        else await drainTokens();
        abort.current = null;
        setStreaming(false);
      }
    },
    [answerWords, commentatorCount, discardTokens, drainTokens, patchAnswer, queueToken, streaming, turns],
  );

  const stop = useCallback(() => {
    if (!abort.current) return;
    abort.current.abort();
    discardTokens();
    patchAnswer((turn) => ({ ...turn, stopped: true }));
  }, [discardTokens, patchAnswer]);

  useEffect(() => {
    const sourcePreference = window.localStorage.getItem("jnana-show-sources");
    if (sourcePreference !== null) setShowSources(sourcePreference === "true");

    const countPreference = Number(window.localStorage.getItem("jnana-commentator-count"));
    if (Number.isInteger(countPreference) && countPreference >= 1 && countPreference <= 5) {
      setCommentatorCount(countPreference);
    }
    const wordsPreference = Number(window.localStorage.getItem("jnana-answer-words"));
    if (wordsPreference >= MIN_ANSWER_WORDS && wordsPreference <= MAX_ANSWER_WORDS) {
      setAnswerWords(wordsPreference);
    }
    setPreferencesLoaded(true);
  }, []);

  useEffect(() => {
    if (preferencesLoaded && seed && !seeded.current) {
      seeded.current = true;
      void send(seed);
    }
  }, [preferencesLoaded, seed, send]);

  useEffect(() => setActionsHost(document.getElementById(HEADER_ACTIONS_ID)), []);

  // Track whether the reader is at the end. Scrolling up to re-read pauses the follow.
  useEffect(() => {
    const onScroll = () => {
      const near = followingLatest();
      follow.current = near;
      setAwayFromEnd(!near);
    };
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  // Only while a reply is being written (that is when the marker exists): once it is finished
  // the page stays where it is instead of jumping down to the sources.
  useEffect(() => {
    if (follow.current) scrollToLatest();
  }, [turns]);

  const jumpToLatest = () => {
    follow.current = true;
    setAwayFromEnd(false);
    scrollToLatest();
  };

  const updateSourcesVisibility = (next: boolean) => {
    setShowSources(next);
    window.localStorage.setItem("jnana-show-sources", String(next));
  };

  const updateCommentatorCount = (next: number) => {
    setCommentatorCount(next);
    window.localStorage.setItem("jnana-commentator-count", String(next));
  };

  const updateAnswerWords = (next: number) => {
    setAnswerWords(next);
    window.localStorage.setItem("jnana-answer-words", String(next));
  };

  const newConversation = () => {
    if (streaming) return;
    setTurns([]);
    setSettingsOpen(false);
  };

  return (
    <div className="flex flex-1 flex-col">
      {actionsHost &&
        createPortal(
          <>
            <button
              type="button"
              onClick={newConversation}
              disabled={streaming || turns.length === 0}
              className="min-h-11 px-3 text-base text-ink-faint transition-colors hover:text-ink disabled:cursor-not-allowed disabled:opacity-40"
            >
              New chat
            </button>
            <button
              type="button"
              onClick={() => setSettingsOpen((open) => !open)}
              aria-expanded={settingsOpen}
              aria-controls="settings-panel"
              className={`min-h-11 border-b px-3 text-base text-ink transition-colors hover:text-gold-ink ${
                settingsOpen ? "border-gold" : "border-transparent"
              }`}
            >
              Settings
            </button>
          </>,
          actionsHost,
        )}

      <div className="flex-1 px-4 pb-44 pt-6 sm:px-8 sm:pt-10">
        <div className="mx-auto max-w-reading">
          {settingsOpen && (
            <section id="settings-panel" className="animate-fade-rise mb-8 border border-rule bg-surface p-5 sm:mb-10 sm:p-7" aria-label="Settings">
              <h2 className="font-display text-3xl font-light text-ink">Commentators</h2>

              <div className="mt-5 grid grid-cols-5 gap-2" role="group" aria-label="Number of commentators">
                {COMMENTATOR_COUNTS.map((count) => (
                  <button
                    key={count}
                    type="button"
                    onClick={() => updateCommentatorCount(count)}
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

              <div className="mt-7 border-t border-rule pt-5">
                <label htmlFor="answer-length" className="flex items-baseline justify-between gap-5">
                  <span className="font-display text-2xl text-ink">Answer length</span>
                  <span className="text-base text-ink-soft">About {answerWords} words</span>
                </label>
                <input
                  id="answer-length"
                  type="range"
                  min={MIN_ANSWER_WORDS}
                  max={MAX_ANSWER_WORDS}
                  step={10}
                  value={answerWords}
                  onChange={(event) => updateAnswerWords(Number(event.target.value))}
                  className="mt-3 h-11 w-full cursor-pointer accent-gold-ink"
                />
                <div className="flex justify-between text-sm text-ink-faint">
                  <span>{MIN_ANSWER_WORDS} words</span>
                  <span>{MAX_ANSWER_WORDS} words</span>
                </div>
              </div>

              <button
                type="button"
                onClick={() => updateSourcesVisibility(!showSources)}
                aria-pressed={showSources}
                className="mt-7 flex min-h-14 w-full items-center justify-between gap-5 border-t border-rule pt-5 text-left"
              >
                <span>
                  <span className="block font-display text-2xl text-ink">Show sources</span>
                  <span className="mt-1 block text-sm leading-relaxed text-ink-faint sm:text-base">
                    List the verses behind each answer.
                  </span>
                </span>
                <span className={`shrink-0 border px-3 py-1 text-sm uppercase tracking-widest-xs ${showSources ? "border-gold-ink text-gold-ink" : "border-rule text-ink-faint"}`}>
                  {showSources ? "On" : "Off"}
                </span>
              </button>
            </section>
          )}

          {turns.length === 0 && (
            <div className="animate-fade-rise text-center">
              <p className="diamond font-display text-4xl font-light leading-tight text-ink sm:text-5xl">
                Ask about the Gita
              </p>
              <p className="mx-auto mt-5 max-w-reading text-base leading-relaxed text-ink-faint sm:text-lg">
                Answers draw on {commentators(commentatorCount)} and cite each verse.
              </p>
              <ul className="mt-8 space-y-2 text-left sm:mt-10 sm:space-y-3">
                {OPENERS.map((opener) => (
                  <li key={opener}>
                    <button
                      type="button"
                      onClick={() => void send(opener)}
                      className="min-h-14 w-full border-b border-rule/70 py-3 text-left font-display text-xl leading-snug text-ink-soft transition-colors hover:text-gold-ink sm:text-2xl"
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
                  <p className="sr-only">You asked</p>
                  <p className="border-l-2 border-gold-soft pl-4 font-display text-2xl leading-relaxed text-ink sm:pl-5 sm:text-3xl">
                    {turn.content}
                  </p>
                </>
              ) : (
                <Reply
                  content={turn.content}
                  sources={turn.sources}
                  error={turn.error}
                  stopped={turn.stopped}
                  streaming={streaming && index === turns.length - 1}
                  showSources={showSources}
                />
              )}
            </article>
          ))}
        </div>
      </div>

      <Composer
        onSend={send}
        onStop={stop}
        streaming={streaming}
        showJump={streaming && awayFromEnd}
        onJump={jumpToLatest}
      />
    </div>
  );
}
