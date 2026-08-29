"use client";

import Link from "next/link";
import { Fragment, useEffect, useState } from "react";
import type { CourseData } from "@/lib/courses/types";
import { isLevelUnlocked, readProgress, type CourseProgress } from "@/lib/courses/progress";

export default function LevelMap({ course }: { course: CourseData }) {
  const [progress, setProgress] = useState<CourseProgress | null>(null);

  useEffect(() => {
    setProgress(readProgress(course.id));
  }, [course.id]);

  const completed = progress?.completedLevels ?? [];
  const currentIndex = course.levels.findIndex((level) => !completed.includes(level.id));

  return (
    <main className="mx-auto max-w-6xl px-5 sm:px-8">
      <section className="py-14 sm:py-20">
        <p className="text-sm uppercase tracking-widest-xs text-ink-faint">
          <Link href="/learn" className="transition-colors hover:text-gold">
            Learn
          </Link>
          {" · "}
          {course.subtitle}
        </p>
        <h1 className="mt-5 font-display text-5xl font-light text-ink sm:text-6xl">{course.title}</h1>
        <div className="mt-6 h-[3px] max-w-sm overflow-hidden bg-rule">
          <div
            className="h-full bg-gold transition-[width] duration-700 ease-out"
            style={{
              width: `${course.levels.length > 0 ? (completed.length / course.levels.length) * 100 : 0}%`,
            }}
          />
        </div>
        <p className="mt-3 text-xs uppercase tracking-widest-xs text-ink-faint">
          {completed.length} of {course.levels.length} lessons complete
          {progress && progress.quizStats.right + progress.quizStats.wrong > 0 && (
            <span className="ml-4 text-gold">
              {progress.quizStats.right} of {progress.quizStats.right + progress.quizStats.wrong} checks right
            </span>
          )}
        </p>
      </section>

      <section className="grid gap-14 pb-24 lg:grid-cols-[minmax(0,1fr)_19rem] lg:gap-20">
        <ol className="relative max-w-3xl">
          <span
            aria-hidden
            className="absolute left-[13px] top-10 hidden h-[calc(100%-5rem)] w-px bg-rule sm:block"
          />
          {course.levels.map((level, index) => {
            const isComplete = completed.includes(level.id);
            const isCurrent = index === currentIndex;
            const unlocked =
              index === 0 ||
              (progress !== null &&
                isLevelUnlocked(progress, index, course.levels[index - 1].id));
            const showStage = index === 0 || level.stage !== course.levels[index - 1].stage;

            return (
              <Fragment key={level.id}>
                {showStage && (
                  <li className="pb-2 pt-8 first:pt-0 sm:pl-16">
                    <p className="font-display text-2xl text-gold">{level.stage}</p>
                  </li>
                )}
                <li className="group relative sm:pl-16">
                  <span
                    aria-hidden
                    className={`absolute left-0 top-[2.6rem] hidden h-7 w-7 rotate-45 border transition-all duration-300 sm:block ${
                      isComplete
                        ? "border-gold bg-gold"
                        : isCurrent
                          ? "animate-glow-ring border-gold bg-gold"
                          : "border-rule bg-parchment group-hover:border-gold-soft"
                    }`}
                  />
                  {unlocked ? (
                    <Link
                      href={`/learn/${course.id}/${level.id}`}
                      className={`block border-b border-rule/70 py-7 transition-all duration-300 hover:pl-2 ${
                        isCurrent ? "sm:-ml-4 sm:border sm:border-gold/50 sm:bg-surface sm:px-4" : ""
                      }`}
                    >
                      <LevelRow level={level} isComplete={isComplete} isCurrent={isCurrent} dim={false} />
                    </Link>
                  ) : (
                    <div className="block border-b border-rule/70 py-7 opacity-60">
                      <LevelRow level={level} isComplete={false} isCurrent={false} dim />
                    </div>
                  )}
                </li>
              </Fragment>
            );
          })}
        </ol>

        <aside className="self-start border border-rule bg-surface p-6 lg:sticky lg:top-28">
          <p className="text-sm uppercase tracking-widest-xs text-ink-faint">Your companion</p>
          <h2 className="mt-3 font-display text-3xl font-light text-ink">Jñāna</h2>
          <p className="mt-3 text-base leading-relaxed text-ink-soft">
            Ask anything as you walk. Answers cite chapter, verse, and commentator.
          </p>
          <Link
            href="/ask"
            className="mt-6 inline-flex items-center gap-2 font-display text-xl text-gold transition-colors hover:text-ink"
          >
            Enter the conversation <span aria-hidden>→</span>
          </Link>
        </aside>
      </section>
    </main>
  );
}

function LevelRow({
  level,
  isComplete,
  isCurrent,
  dim,
}: {
  level: CourseData["levels"][number];
  isComplete: boolean;
  isCurrent: boolean;
  dim: boolean;
}) {
  return (
    <>
      <div className="flex flex-wrap items-baseline gap-x-4 gap-y-1">
        <h3
          className={`font-display text-3xl font-light transition-colors duration-300 ${
            dim || isComplete ? "text-ink-faint" : "text-ink group-hover:text-gold"
          }`}
        >
          {level.name}
        </h3>
        <span className="font-display text-lg text-ink-faint">{level.reference}</span>
      </div>
      <p className="mt-3 max-w-reading text-base leading-[1.8] text-ink-soft">{level.summary}</p>
      <div className="mt-4 flex flex-wrap items-center gap-x-5 text-xs uppercase tracking-widest-xs text-ink-faint">
        <span>{level.slides.length} slides</span>
        {isComplete && <span className="text-gold">Complete ✦</span>}
        {isCurrent && <span className="text-gold">Continue →</span>}
        {dim && <span>Finish the lesson before this one</span>}
      </div>
    </>
  );
}
