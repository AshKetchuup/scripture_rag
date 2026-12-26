import Link from "next/link";
import type { GraphData } from "@/lib/graph";

/** A small button for a verse or a topic. */
export function Chip({ children, onClick, label }: { children: React.ReactNode; onClick: () => void; label?: string }) {
  return (
    <button
      type="button"
      onClick={onClick}
      aria-label={label}
      className="min-h-9 border border-rule bg-surface px-3 py-1 text-sm text-ink-soft transition-colors hover:border-gold hover:text-ink"
    >
      {children}
    </button>
  );
}

export function PanelHeading({ children }: { children: React.ReactNode }) {
  return <h3 className="mb-3 mt-7 text-sm font-medium text-ink">{children}</h3>;
}

export function AskLink({ question }: { question: string }) {
  return (
    <Link
      href={`/ask?q=${encodeURIComponent(question)}`}
      className="mt-8 inline-block border-b-2 border-gold pb-1 font-display text-xl text-ink transition-colors hover:text-gold-ink"
    >
      Ask about this
    </Link>
  );
}

export const FIELD = "min-h-11 border border-rule bg-surface px-3 text-base text-ink focus-visible:outline-offset-2";

export function TopicSelect({ graph, value, onChange }: { graph: GraphData; value: string; onChange: (id: string) => void }) {
  return (
    <label className="flex flex-wrap items-center gap-x-3 gap-y-1 text-sm text-ink-faint">
      Topic
      <select value={value} onChange={(event) => onChange(event.target.value)} className={FIELD}>
        {Object.entries(graph.groups).map(([group, name]) => (
          <optgroup key={group} label={name}>
            {graph.topics
              .filter((topic) => topic.group === group)
              .map((topic) => (
                <option key={topic.id} value={topic.id}>
                  {topic.label}
                </option>
              ))}
          </optgroup>
        ))}
      </select>
    </label>
  );
}
