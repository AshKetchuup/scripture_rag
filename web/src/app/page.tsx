import Link from "next/link";
import { STAGES } from "@/lib/path";
import BackendStatus from "@/components/BackendStatus";

export default function Home() {
  return (
    <main className="mx-auto max-w-5xl px-6">
      <section className="py-28 text-center sm:py-36">
        <p className="text-[10px] uppercase tracking-widest-xs text-ink-faint">
          Seven hundred verses · Eighteen chapters
        </p>
        <h1 className="mt-8 font-display text-5xl font-light leading-[1.1] text-ink sm:text-7xl">
          A quiet way
          <br />
          through the Gītā
        </h1>
        <p className="mx-auto mt-8 max-w-reading text-[15px] leading-[1.9] text-ink-soft">
          Walk the teaching in six stages, and ask anything along the way. Every answer is drawn
          from the verses and their classical commentaries — and shows you exactly which ones.
        </p>
        <div className="mt-12 flex items-center justify-center gap-8">
          <Link
            href="/ask"
            className="border-b border-gold pb-1 font-display text-lg text-ink transition-colors hover:text-gold"
          >
            Ask Jñāna
          </Link>
          <a
            href="#path"
            className="border-b border-transparent pb-1 font-display text-lg text-ink-faint transition-colors hover:border-rule hover:text-ink"
          >
            Begin the path
          </a>
        </div>
      </section>

      <div className="rule" />

      <section id="path" className="py-24">
        <p className="diamond text-center text-[10px] uppercase tracking-widest-xs text-ink-faint">
          The path
        </p>

        <ol className="relative mx-auto mt-16 max-w-3xl">
          {/* The single vertical thread the whole path hangs from. */}
          <span
            aria-hidden
            className="absolute left-[7px] top-2 hidden h-[calc(100%-1rem)] w-px bg-rule sm:block"
          />
          {STAGES.map((stage) => (
            <li key={stage.slug} className="group relative sm:pl-16">
              <Link
                href={`/ask?q=${encodeURIComponent(stage.question)}`}
                className="block border-b border-rule/60 py-10"
              >
                <span
                  aria-hidden
                  className="absolute left-0 top-[3.1rem] hidden h-[15px] w-[15px] rotate-45 border border-rule bg-parchment transition-colors group-hover:border-gold group-hover:bg-gold-soft sm:block"
                />
                <div className="flex items-baseline gap-4">
                  <span className="font-display text-sm text-gold">{stage.numeral}</span>
                  <h2 className="font-display text-3xl font-light text-ink transition-colors group-hover:text-gold">
                    {stage.sanskrit}
                  </h2>
                  <span className="font-display text-xl text-ink-faint">{stage.title}</span>
                </div>
                <p className="mt-3 max-w-reading text-[15px] leading-[1.9] text-ink-soft">
                  {stage.summary}
                </p>
                <p className="mt-4 text-[10px] uppercase tracking-widest-xs text-ink-faint">
                  {stage.chapters} · Ask about this stage
                </p>
              </Link>
            </li>
          ))}
        </ol>
      </section>

      <div className="rule" />

      <footer className="flex flex-col items-center gap-3 py-12 text-[10px] uppercase tracking-widest-xs text-ink-faint">
        <BackendStatus />
        <p>Grounded in the Bhagavad Gītā · answers cite chapter, verse, and commentator</p>
      </footer>
    </main>
  );
}
