import Link from "next/link";
import { STAGES } from "@/lib/path";
import BackendStatus from "@/components/BackendStatus";

export default function Home() {
  return (
    <main className="mx-auto max-w-6xl px-5 sm:px-8">
      <section className="grid gap-12 py-20 sm:py-28 lg:grid-cols-[minmax(0,1fr)_19rem] lg:items-end lg:gap-20">
        <div>
          <p className="text-sm uppercase tracking-widest-xs text-ink-faint">
            Seven hundred verses · Eighteen chapters
          </p>
          <h1 className="mt-7 max-w-3xl font-display text-5xl font-light leading-[0.98] text-ink sm:text-7xl lg:text-8xl">
            Walk the wisdom.
            <span className="block text-ink-faint">Return to yourself.</span>
          </h1>
          <p className="mt-8 max-w-reading text-lg leading-[1.8] text-ink-soft sm:text-xl">
            Begin with the human question at the heart of the Gītā. Move through six clear stages,
            then bring your own questions to Jñāna along the way.
          </p>
          <div className="mt-10 flex flex-wrap items-center gap-x-8 gap-y-4">
            <a
              href="#path"
              className="border-b-2 border-gold pb-2 font-display text-2xl text-ink transition-colors hover:text-gold"
            >
              Begin the path
            </a>
            <Link
              href="/ask"
              className="border-b border-transparent pb-2 font-display text-xl text-ink-faint transition-colors hover:border-rule hover:text-ink"
            >
              Ask Jñāna
            </Link>
          </div>
        </div>

        <aside className="border-l-2 border-gold/70 pl-6 lg:pb-3">
          <p className="text-sm uppercase tracking-widest-xs text-ink-faint">Your companion</p>
          <h2 className="mt-3 font-display text-4xl font-light text-ink">Jñāna</h2>
          <p className="mt-3 text-base leading-relaxed text-ink-soft">
            A source-grounded conversation with the Gītā and its classical commentators.
          </p>
          <Link
            href="/ask?q=What%20does%20the%20Gita%20say%20about%20doing%20my%20duty%20without%20attachment%20to%20the%20results%3F"
            className="mt-6 inline-flex items-center gap-3 font-display text-xl text-gold transition-colors hover:text-ink"
          >
            Enter the conversation <span aria-hidden>→</span>
          </Link>
        </aside>
      </section>

      <div className="rule" />

      <section id="path" className="grid gap-14 py-20 lg:grid-cols-[minmax(0,1fr)_19rem] lg:gap-20">
        <div>
          <div className="flex items-end justify-between gap-6">
            <div>
              <p className="diamond text-sm uppercase tracking-widest-xs text-ink-faint">The learning path</p>
              <h2 className="mt-5 font-display text-4xl font-light text-ink sm:text-5xl">One teaching, six returns.</h2>
            </div>
            <p className="hidden max-w-[15rem] text-right text-base leading-relaxed text-ink-faint sm:block">
              Choose a stage to open a guided conversation with Jñāna.
            </p>
          </div>

          <ol className="relative mt-12 max-w-4xl sm:mt-16">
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
                    <span className="font-display text-lg text-gold">{stage.numeral}</span>
                    <h3 className="font-display text-3xl font-light text-ink transition-colors group-hover:text-gold sm:text-4xl">
                      {stage.sanskrit}
                    </h3>
                    <span className="font-display text-xl text-ink-faint sm:text-2xl">{stage.title}</span>
                  </div>
                  <p className="mt-4 max-w-reading text-base leading-[1.85] text-ink-soft sm:text-lg">
                    {stage.summary}
                  </p>
                  <div className="mt-5 flex flex-wrap items-center gap-x-5 gap-y-2 text-sm uppercase tracking-widest-xs text-ink-faint">
                    <span>{stage.chapters}</span>
                    <span className="text-gold">{index === 0 ? "Begin here" : "Explore with Jñāna"}</span>
                  </div>
                </Link>
              </li>
            ))}
          </ol>
        </div>

        <aside className="self-start border border-rule bg-surface p-6 lg:sticky lg:top-28">
          <p className="text-sm uppercase tracking-widest-xs text-ink-faint">A question to begin</p>
          <p className="mt-5 font-display text-2xl leading-snug text-ink">
            “What is the right action when every choice feels difficult?”
          </p>
          <p className="mt-4 text-base leading-relaxed text-ink-soft">
            The Gītā begins at a moment of uncertainty, not certainty. Jñāna can help you trace its response.
          </p>
          <Link
            href="/ask?q=Why%20does%20Arjuna%20refuse%20to%20fight%2C%20and%20how%20does%20Krishna%20first%20answer%20him%3F"
            className="mt-7 inline-flex border-b border-gold pb-1 font-display text-xl text-ink transition-colors hover:text-gold"
          >
            Reflect with Jñāna
          </Link>
          <div className="mt-8 border-t border-rule pt-5">
            <BackendStatus />
          </div>
        </aside>
      </section>

      <div className="rule" />

      <footer className="py-10 text-center text-sm uppercase tracking-widest-xs text-ink-faint">
        Grounded in the Bhagavad Gītā · answers cite chapter, verse, and commentator
      </footer>
    </main>
  );
}
