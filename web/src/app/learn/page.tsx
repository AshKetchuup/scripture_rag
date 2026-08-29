import type { Metadata } from "next";
import { listCourseData } from "@/lib/courses";
import PathCard from "@/components/learn/PathCard";

export const metadata: Metadata = {
  title: "Learn · Jñāna",
  description:
    "Short, walkable lessons through the Shastra, one slide at a time, with Jñāna at your side for every question.",
};

export default function LearnPage() {
  const courses = listCourseData();

  return (
    <main className="mx-auto max-w-6xl px-5 sm:px-8">
      <section className="py-16 text-center sm:py-24">
        <p className="diamond text-sm uppercase tracking-widest-xs text-ink-faint">Jñāna · Learn</p>
        <h1 className="mt-6 font-display text-5xl font-light leading-[1.02] text-ink sm:text-7xl">
          Choose your path.
        </h1>
        <p className="mx-auto mt-7 max-w-xl text-lg leading-[1.8] text-ink-soft">
          Short, walkable lessons through the Shastra, one slide at a time, with Jñāna at your side
          for every question.
        </p>
      </section>

      <section className="grid gap-6 pb-16 lg:grid-cols-3">
        {courses.map((course, index) => (
          <PathCard key={course.id} course={course} highlight={index === 0} />
        ))}
      </section>

      <div className="rule" />

      <section className="py-12 text-center">
        <p className="text-sm uppercase tracking-widest-xs text-ink-faint">On the horizon</p>
        <div className="mt-4 flex items-center justify-center gap-10 font-display text-2xl text-ink-faint/70">
          <span>Rāmāyaṇa</span>
          <span aria-hidden className="h-1.5 w-1.5 rotate-45 bg-gold-soft" />
          <span>Mahābhārata</span>
        </div>
      </section>
    </main>
  );
}
