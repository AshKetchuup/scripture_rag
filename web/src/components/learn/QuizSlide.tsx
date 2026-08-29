"use client";

import { useState } from "react";
import type { QuizPayload } from "@/lib/courses/types";
import { recordQuiz } from "@/lib/courses/progress";

export default function QuizSlide({
  payload,
  courseId,
  onContinue,
}: {
  payload: QuizPayload;
  courseId: string;
  onContinue: () => void;
}) {
  const [chosen, setChosen] = useState<number | null>(null);
  const [missed, setMissed] = useState<number[]>([]);
  const answered = chosen === payload.answer;

  const choose = (index: number) => {
    if (answered) return;
    setChosen(index);
    recordQuiz(courseId, index === payload.answer);
    if (index !== payload.answer) {
      setMissed((current) => (current.includes(index) ? current : [...current, index]));
    }
  };

  return (
    <article>
      <p className="text-sm uppercase tracking-widest-xs text-gold">A quick check</p>
      <h2 className="mt-5 font-display text-3xl font-light leading-snug text-ink sm:text-4xl">{payload.prompt}</h2>

      <div className="mt-9 space-y-3">
        {payload.options.map((option, index) => {
          const isRight = answered && index === payload.answer;
          const isMissed = missed.includes(index);
          const isJustWrong = chosen === index && !answered;
          return (
            <button
              key={option}
              type="button"
              onClick={() => choose(index)}
              disabled={answered || isMissed}
              className={`relative block w-full border px-5 py-4 text-left text-base transition-all duration-300 ${
                isRight
                  ? "border-gold bg-gold-soft/30 text-ink"
                  : isMissed
                    ? "border-rule bg-parchment text-ink-faint line-through decoration-ink-faint/50"
                    : isJustWrong
                      ? "animate-ink-shake border-rule bg-parchment text-ink-soft"
                      : "border-rule bg-surface text-ink-soft hover:-translate-y-0.5 hover:border-gold hover:text-ink"
              }`}
            >
              {option}
              {isRight && (
                <span
                  aria-hidden
                  className="animate-seal-stamp absolute right-5 top-1/2 -mt-1.5 block h-3 w-3 bg-gold"
                />
              )}
            </button>
          );
        })}
      </div>

      {answered && (
        <div className="animate-fade-rise mt-8 border-t border-rule/70 pt-5">
          <p className="font-display text-2xl text-gold">Just so.</p>
          <p className="mt-2 text-base leading-[1.8] text-ink-soft">{payload.explain}</p>
          <button
            type="button"
            onClick={onContinue}
            className="group mt-7 inline-flex items-center gap-2 border-b-2 border-gold pb-1 font-display text-2xl text-ink transition-colors hover:text-gold"
          >
            Continue
            <span aria-hidden className="transition-transform duration-300 group-hover:translate-x-1">
              →
            </span>
          </button>
        </div>
      )}
      {!answered && missed.length > 0 && (
        <p className="animate-fade-rise mt-6 text-base text-ink-faint">Not quite. Read the question once more.</p>
      )}
    </article>
  );
}
