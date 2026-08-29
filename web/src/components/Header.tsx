import Link from "next/link";

export default function Header() {
  return (
    <header className="sticky top-0 z-20 border-b border-rule/70 bg-parchment/90 backdrop-blur-md">
      <div className="mx-auto flex h-20 max-w-6xl items-center justify-between px-5 sm:px-8">
        <Link href="/" className="group flex items-baseline gap-3">
          <span className="font-display text-3xl leading-none tracking-tight text-ink">Jñāna</span>
          <span className="hidden text-sm uppercase tracking-widest-xs text-ink-faint transition-colors group-hover:text-gold sm:inline">
            Bhagavad Gītā
          </span>
        </Link>
        <nav className="flex items-center gap-6 text-sm uppercase tracking-widest-xs text-ink-faint sm:gap-9">
          <Link href="/" className="border-b border-gold pb-1 text-ink transition-colors hover:text-gold">
            Path
          </Link>
          <Link href="/learn" className="border-b border-transparent pb-1 transition-colors hover:border-rule hover:text-ink">
            Learn
          </Link>
          <Link href="/ask" className="border-b border-transparent pb-1 transition-colors hover:border-rule hover:text-ink">
            Ask Jñāna
          </Link>
        </nav>
      </div>
    </header>
  );
}
