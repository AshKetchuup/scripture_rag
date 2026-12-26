"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

/** Pages put their own actions here (see Chat) through a portal; empty everywhere else. */
export const HEADER_ACTIONS_ID = "header-actions";

const NAV = [
  { href: "/", label: "Path", active: (pathname: string) => pathname === "/" },
  { href: "/ask", label: "Ask", active: (pathname: string) => pathname.startsWith("/ask") },
  { href: "/graph", label: "Graph", active: (pathname: string) => pathname.startsWith("/graph") },
];

export default function Header() {
  const pathname = usePathname();
  const onAsk = pathname.startsWith("/ask");

  return (
    <header className="sticky top-0 z-20 border-b border-rule/70 bg-parchment/90 pt-[env(safe-area-inset-top)] backdrop-blur-md">
      {/* The graph page is wider than the rest, and the wordmark lines up with the page under it. */}
      <div
        className={`mx-auto flex h-14 items-center justify-between gap-4 px-5 sm:px-8 ${
          pathname.startsWith("/graph") ? "max-w-[86rem]" : "max-w-6xl"
        }`}
      >
        <div className="flex min-w-0 items-center gap-6 sm:gap-9">
          <Link href="/" className="group flex items-baseline gap-3">
            <span className="font-display text-3xl leading-none tracking-tight text-ink">Jnana</span>
            <span className="hidden text-sm uppercase tracking-widest-xs text-ink-faint transition-colors group-hover:text-gold-ink lg:inline">
              Bhagavad Gita
            </span>
          </Link>
          {/* On a phone the Ask page needs the room for New and Settings; the wordmark links home. */}
          <nav
            aria-label="Main"
            className={`items-center gap-6 text-sm uppercase tracking-widest-xs text-ink-faint sm:flex sm:gap-9 ${
              onAsk ? "hidden" : "flex"
            }`}
          >
            {NAV.map((item) => {
              const current = item.active(pathname);
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  aria-current={current ? "page" : undefined}
                  className={`border-b py-1 transition-colors hover:text-gold-ink ${
                    current ? "border-gold text-ink" : "border-transparent hover:border-rule"
                  }`}
                >
                  {item.label}
                </Link>
              );
            })}
          </nav>
        </div>
        <div id={HEADER_ACTIONS_ID} className="flex shrink-0 items-center gap-1" />
      </div>
    </header>
  );
}
