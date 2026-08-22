"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import type { CourseData } from "@/lib/courses/types";
import { readProgress, type CourseProgress } from "@/lib/courses/progress";

export default function PathCard({ course, highlight }: { course: CourseData; highlight?: boolean }) {
  const [progress, setProgress] = useState<CourseProgress | null>(null);

  useEffect(() => {
    setProgress(readProgress(course.id));
  }, [course.id]);

  const completed = progress?.completedLevels.length ?? 0;
  const total = course.levels.length;
  const percent = total > 0 ? Math.round((completed / total) * 100) : 0;
  const resumeLevel =
    course.levels.find((level) => level.id === progress?.levelId && !progress?.completedLevels.includes(level.id)) ??
    course.levels.find((level) => !progress?.completedLevels.includes(level.id)) ??
    course.levels[0] ??
    null;

  if (course.locked) {
    return (
      <div className="group relative flex flex-col border border-rule bg-surface/60 p-8 transition-all duration-300 hover:border-gold-soft">
        <span
          aria-hidden
          className="absolute right-6 top-6 flex h-9 w-9 items-center justify-center rounded-full border border-rule bg-parchment text-sm text-ink-faint transition-colors duration-300 group-hover:border-gold-soft group-hover:text-gold"
        >
          ✦
        </span>
        <p className="text-sm uppercase tracking-widest-xs text-ink-faint">{course.kicker}</p>
        <h2 className="mt-4 font-display text-4xl font-light text-ink-faint">{course.title}</h2>
        <p className="mt-1 font-display text-lg text-gold-soft">{course.subtitle}</p>
        <p className="mt-4 flex-1 text-[15px] leading-[1.75] text-ink-soft/80">{course.description}</p>
        <p className="mt-6 text-xs uppercase tracking-widest-xs text-ink-faint">{course.lockedNote}</p>
      </div>
    );
  }

  return (
    <Link
      href={`/learn/${course.id}`}
      className={`group flex flex-col p-8 transition-all duration-300 hover:-translate-y-1 hover:shadow-[0_12px_32px_-16px_rgba(31,27,22,0.25)] ${
        highlight ? "border border-gold/60 bg-surface" : "border border-rule bg-surface"
      }`}
    >
      <p className="text-sm uppercase tracking-widest-xs text-gold">{course.kicker}</p>
      <h2 className="mt-4 font-display text-4xl font-light text-ink transition-colors duration-300 group-hover:text-gold">
        {course.title}
      </h2>
      <p className="mt-1 font-display text-lg text-gold">{course.subtitle}</p>
      <p className="mt-4 flex-1 text-[15px] leading-[1.75] text-ink-soft">{course.description}</p>

      <div className="mt-7 h-[3px] w-full overflow-hidden bg-rule">
        <div
          className="h-full bg-gold transition-[width] duration-700 ease-out"
          style={{ width: `${Math.max(percent, progress ? 2 : 0)}%` }}
        />
      </div>
      <p className="mt-3 text-xs uppercase tracking-widest-xs text-ink-faint">
        {completed} of {total} lessons complete
      </p>
      <span className="mt-4 inline-flex items-center gap-2 font-display text-xl text-ink transition-colors duration-300 group-hover:text-gold">
        {completed === 0 ? "Begin" : "Continue"}
        {resumeLevel ? `: ${resumeLevel.name}` : ""}
        <span aria-hidden className="transition-transform duration-300 group-hover:translate-x-1">
          →
        </span>
      </span>
    </Link>
  );
}
