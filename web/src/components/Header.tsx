import Link from "next/link";

export default function Header() {
  return (
    <header className="sticky top-0 z-20 border-b border-rule/70 bg-parchment/85 backdrop-blur-sm">
      <div className="mx-auto flex h-16 max-w-5xl items-center justify-between px-6">
        <Link href="/" className="group flex items-baseline gap-3">
          <span className="font-display text-2xl leading-none tracking-tight text-ink">Jñāna</span>
          <span className="hidden text-[11px] uppercase tracking-widest-xs text-ink-faint transition-colors group-hover:text-gold sm:inline">
            Bhagavad Gītā
          </span>
        </Link>
        <nav className="flex items-center gap-8 text-[11px] uppercase tracking-widest-xs text-ink-faint">
          <Link href="/" className="transition-colors hover:text-ink">
            Path
          </Link>
          <Link href="/ask" className="transition-colors hover:text-ink">
            Ask
          </Link>
        </nav>
      </div>
    </header>
  );
}
