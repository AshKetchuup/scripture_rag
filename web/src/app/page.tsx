import Link from "next/link";
import { STAGES } from "@/lib/path";
import BackendStatus from "@/components/BackendStatus";

export default function Home() {
  // `w-full`: <body> is a flex column, where an item with auto margins shrinks to its content
  // instead of stretching, which left this page narrower than the header and off-centre.
  return (
    <main className="mx-auto w-full max-w-6xl px-5 sm:px-8">
      <section className="py-20 sm:py-28">
        <p className="text-balance text-sm uppercase tabular-nums tracking-widest-xs text-ink-faint">
          <span className="whitespace-nowrap">719 verses</span> · <span className="whitespace-nowrap">18 chapters</span> ·{" "}
          <span className="whitespace-nowrap">5 commentators</span>
        </p>
        <h1 className="mt-7 max-w-3xl font-display text-[2.5rem] font-light leading-[0.98] text-ink sm:text-7xl lg:text-8xl">
          Walk the wisdom.
          <span className="block text-ink-faint">Return to yourself.</span>
        </h1>
        <p className="mt-8 max-w-reading text-pretty text-lg leading-[1.8] text-ink-soft sm:text-xl">
          Ask a question about the Bhagavad Gita. Each answer cites the verse and the commentator.
          Today the library is the Gita and five English commentaries.
        </p>
        <div className="mt-10 flex flex-wrap items-center gap-x-8 gap-y-4">
          <Link
            href="/ask"
            className="border-b-2 border-gold pb-2 font-display text-2xl text-ink transition-colors hover:text-gold-ink"
          >
            Ask a question
          </Link>
          <a
            href="#path"
            className="border-b border-transparent pb-2 font-display text-xl text-ink-faint transition-colors hover:border-rule hover:text-ink"
          >
            Read it in six stages
          </a>
          <Link
            href="/graph"
            className="border-b border-transparent pb-2 font-display text-xl text-ink-faint transition-colors hover:border-rule hover:text-ink"
          >
            See how its ideas connect
          </Link>
        </div>
      </section>

      <div className="rule" />

      <section id="path" className="py-20">
        <div className="max-w-4xl">
          <div className="flex items-end justify-between gap-6">
            <div>
              <p className="diamond text-sm uppercase tracking-widest-xs text-ink-faint">The learning path</p>
              <h2 className="mt-5 text-balance font-display text-4xl font-light text-ink sm:text-5xl">
                Six stages through the Gita
              </h2>
            </div>
            <p className="hidden max-w-[15rem] text-pretty text-right text-base leading-relaxed text-ink-faint sm:block">
              Each stage opens a question on that part of the text.
            </p>
          </div>

          <ol className="relative mt-12 sm:mt-16">
            {/* The single vertical thread the whole path hangs from. */}
            <span
              aria-hidden
              className="absolute left-[19px] top-8 hidden h-[calc(100%-4rem)] w-px bg-rule sm:block"
            />
            {STAGES.map((stage, index) => (
              <li key={stage.slug} className="group relative sm:pl-20">
                <Link
                  href={`/ask?q=${encodeURIComponent(stage.question)}`}
                  className={`relative block border-b border-rule/70 py-8 transition-colors sm:py-10 ${
                    index === 0 ? "sm:-ml-5 sm:rounded-sm sm:border sm:border-gold/50 sm:bg-surface sm:px-5" : ""
                  }`}
                >
                  <span
                    aria-hidden
                    className={`absolute -left-20 top-[3.3rem] hidden h-10 w-10 rotate-45 border sm:block ${
                      index === 0
                        ? "border-gold bg-gold shadow-[0_0_0_6px_var(--parchment)]"
                        : "border-rule bg-parchment transition-colors group-hover:border-gold group-hover:bg-gold-soft"
                    }`}
                  />
                  <div className="flex flex-wrap items-baseline gap-x-4 gap-y-1">
                    <span className="font-display text-lg text-gold-ink">{stage.numeral}</span>
                    <h3 className="font-display text-3xl font-light text-ink transition-colors group-hover:text-gold-ink sm:text-4xl">
                      {stage.sanskrit}
                    </h3>
                    <span className="font-display text-xl text-ink-faint sm:text-2xl">{stage.title}</span>
                  </div>
                  <p className="mt-4 max-w-reading text-pretty text-base leading-[1.85] text-ink-soft sm:text-lg">
                    {stage.summary}
                  </p>
                  <div className="mt-5 flex flex-wrap items-center gap-x-5 gap-y-2 text-sm uppercase tracking-widest-xs text-ink-faint">
                    <span>{stage.chapters}</span>
                    <span className="text-gold-ink">{index === 0 ? "Start here" : "Ask about this stage"}</span>
                  </div>
                </Link>
              </li>
            ))}
          </ol>
        </div>
      </section>

      <div className="rule" />

      <footer className="grid gap-3 py-10 text-center text-sm text-ink-faint">
        <p className="uppercase tracking-widest-xs">Source: Bhagavad Gita, 719 verses, five English commentaries.</p>
        <div className="flex justify-center">
          <BackendStatus />
        </div>
      </footer>
    </main>
  );
}
