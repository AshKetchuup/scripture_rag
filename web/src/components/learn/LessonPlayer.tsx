"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useMemo, useRef, useState } from "react";
import { materialize } from "@/lib/courses";
import type { CourseData, SlideNode } from "@/lib/courses/types";
import { completeLevel, readProgress, saveCursor } from "@/lib/courses/progress";
import JnanaPanel, { type JnanaPanelHandle } from "./JnanaPanel";
import QuizSlide from "./QuizSlide";

export default function LessonPlayer({ course, levelId }: { course: CourseData; levelId: string }) {
  const router = useRouter();
  const materialized = useMemo(() => materialize(course), [course]);
  const level = useMemo(
    () => materialized.levels.find((entry) => entry.id === levelId) ?? null,
    [materialized, levelId],
  );

  const [slide, setSlide] = useState<SlideNode | null>(level?.head ?? null);
  const [direction, setDirection] = useState<"forward" | "back">("forward");
  const [finished, setFinished] = useState(false);
  const panel = useRef<JnanaPanelHandle>(null);
  const restored = useRef(false);

  // Restore the cursor once, then keep it saved as the reader walks.
  useEffect(() => {
    if (restored.current || !level) return;
    restored.current = true;
    const progress = readProgress(course.id);
    if (progress.levelId === level.id && progress.slideId) {
      const saved = level.slides.find((entry) => entry.id === progress.slideId);
      if (saved) setSlide(saved);
    }
  }, [course.id, level]);

  useEffect(() => {
    if (level && slide) saveCursor(course.id, level.id, slide.id);
  }, [course.id, level, slide]);

  if (!level || !slide) return null;

  const total = level.slides.length;

  const goForward = () => {
    if (slide.next) {
      setDirection("forward");
      setSlide(slide.next);
    } else {
      completeLevel(course.id, level.id);
      setFinished(true);
    }
  };

  const goBack = () => {
    if (finished) {
      setFinished(false);
      return;
    }
    if (slide.prev) {
      setDirection("back");
      setSlide(slide.prev);
    }
  };

  const nextLevel = level.next;

  return (
    <div className="flex min-h-[calc(100vh-5rem)] flex-col">
      <div className="border-b border-rule/70">
        <div className="mx-auto flex h-12 max-w-7xl items-center justify-between gap-4 px-5 sm:px-8">
          <Link
            href={`/learn/${course.id}`}
            className="truncate text-xs uppercase tracking-widest-xs text-ink-faint transition-colors hover:text-gold"
          >
            ← {course.title} · {level.stage} · {level.name}
          </Link>
          <span className="shrink-0 text-xs uppercase tracking-widest-xs text-ink-faint">
            {finished ? "Complete" : `Slide ${slide.index + 1} of ${total}`}
          </span>
        </div>
        <div className="h-[3px] w-full bg-rule">
          <div
            className="h-full bg-gold transition-[width] duration-500 ease-out"
            style={{ width: `${finished ? 100 : ((slide.index + 1) / total) * 100}%` }}
          />
        </div>
      </div>

      <div className="mx-auto grid w-full max-w-7xl flex-1 lg:grid-cols-[minmax(0,1fr)_22rem]">
        <div className="px-5 py-12 sm:px-10 sm:py-16">
          {finished ? (
            <div className="animate-fade-rise mx-auto max-w-reading text-center">
              <span
                aria-hidden
                className="animate-seal-stamp mx-auto block h-12 w-12 border border-gold bg-gold"
              />
              <h2 className="mt-8 font-display text-5xl font-light text-ink">Lesson complete.</h2>
              <p className="mx-auto mt-5 max-w-md text-lg leading-[1.8] text-ink-soft">
                {level.name} is finished.{" "}
                {nextLevel ? `The path continues with ${nextLevel.name}.` : "You have reached the end of this path."}
              </p>
              <div className="mt-10 flex flex-wrap items-center justify-center gap-x-8 gap-y-4">
                {nextLevel && (
                  <button
                    type="button"
                    onClick={() => router.push(`/learn/${course.id}/${nextLevel.id}`)}
                    className="border-b-2 border-gold pb-1 font-display text-2xl text-ink transition-colors hover:text-gold"
                  >
                    Continue the path →
                  </button>
                )}
                <Link
                  href={`/learn/${course.id}`}
                  className="border-b border-transparent pb-1 font-display text-xl text-ink-faint transition-colors hover:border-rule hover:text-ink"
                >
                  Back to the path
                </Link>
              </div>
            </div>
          ) : (
            <div
              key={slide.id}
              className={`mx-auto max-w-reading ${direction === "forward" ? "animate-slide-forward" : "animate-slide-back"}`}
            >
              <Slide
                slide={slide}
                courseId={course.id}
                onAsk={(question) => panel.current?.ask(question)}
                onAnswered={goForward}
              />
              {slide.kind !== "quiz" && (
                <div className="mt-12 flex items-center justify-between border-t border-rule/70 pt-6">
                  <button
                    type="button"
                    onClick={goBack}
                    disabled={!slide.prev}
                    className="text-xs uppercase tracking-widest-xs text-ink-faint transition-colors hover:text-ink disabled:invisible"
                  >
                    ← Previous
                  </button>
                  <button
                    type="button"
                    onClick={goForward}
                    className="group inline-flex items-center gap-2 border-b-2 border-gold pb-1 font-display text-2xl text-ink transition-colors hover:text-gold"
                  >
                    Continue
                    <span aria-hidden className="transition-transform duration-300 group-hover:translate-x-1">
                      →
                    </span>
                  </button>
                </div>
              )}
            </div>
          )}
        </div>

        <JnanaPanel
          ref={panel}
          ready={course.jnanaReady}
          context={`The learner is on "${level.name}" (${level.reference}) in ${course.title}.`}
        />
      </div>
    </div>
  );
}

function Slide({
  slide,
  courseId,
  onAsk,
  onAnswered,
}: {
  slide: SlideNode;
  courseId: string;
  onAsk: (question: string) => void;
  onAnswered: () => void;
}) {
  const payload = slide.payload;

  if (payload.variant === "reading") {
    return (
      <article>
        <span aria-hidden className="mb-6 block h-1.5 w-1.5 rotate-45 bg-gold opacity-75" />
        <h2 className="font-display text-4xl font-light leading-tight text-ink sm:text-5xl">{payload.heading}</h2>
        {payload.body.split("\n\n").map((paragraph, index) => (
          <p key={index} className="mt-6 text-lg leading-[1.9] text-ink-soft">
            {paragraph}
          </p>
        ))}
      </article>
    );
  }

  if (payload.variant === "verse") {
    return (
      <article>
        <span aria-hidden className="mb-6 block h-1.5 w-1.5 rotate-45 bg-gold opacity-75" />
        <div className="border-l-2 border-gold pl-6 sm:pl-8">
          <p className="font-display text-2xl leading-relaxed text-ink sm:text-3xl">{payload.sanskrit}</p>
          <p className="mt-5 text-lg leading-[1.85] text-ink-soft">{payload.translation}</p>
          <p className="mt-5 text-xs uppercase tracking-widest-xs text-gold">{payload.ref}</p>
        </div>
        {payload.note && (
          <p className="mt-8 border-t border-rule/70 pt-5 text-base leading-[1.8] text-ink-faint">{payload.note}</p>
        )}
      </article>
    );
  }

  if (payload.variant === "reflect") {
    return (
      <article>
        <span aria-hidden className="mb-6 block h-1.5 w-1.5 rotate-45 bg-gold opacity-75" />
        <p className="text-sm uppercase tracking-widest-xs text-ink-faint">A moment to reflect</p>
        <p className="mt-6 font-display text-3xl font-light leading-snug text-ink sm:text-4xl">{payload.prompt}</p>
        <button
          type="button"
          onClick={() => onAsk(payload.askJnana)}
          className="group mt-9 inline-flex items-center gap-2 border-b border-gold pb-1 font-display text-xl text-gold transition-colors hover:text-ink"
        >
          Reflect with Jñāna
          <span aria-hidden className="transition-transform duration-300 group-hover:translate-x-1">
            →
          </span>
        </button>
      </article>
    );
  }

  return <QuizSlide key={slide.id} payload={payload} courseId={courseId} onContinue={onAnswered} />;
}
