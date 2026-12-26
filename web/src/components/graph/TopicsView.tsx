"use client";

import { useMemo, useState } from "react";
import { neighboursOf } from "@/lib/graph";
import type { ViewProps } from "./GraphExplorer";
import { AskLink, Chip, PanelHeading } from "./parts";

export default function TopicsView({ graph, place, go }: ViewProps) {
  const [hovered, setHovered] = useState<string | null>(null);
  const byId = useMemo(() => new Map(graph.topics.map((topic) => [topic.id, topic])), [graph]);
  const selected = place.topic ? byId.get(place.topic) : undefined;
  const active = hovered ?? selected?.id ?? null;
  const near = useMemo(
    () => new Set(active ? neighboursOf(graph.edges, active).map((neighbour) => neighbour.id) : []),
    [active, graph],
  );

  return (
    <div className="grid gap-x-10 gap-y-8 lg:grid-cols-[minmax(0,1fr)_21rem]">
      <div className="min-w-0 overflow-x-auto">
        <svg
          viewBox={`0 0 ${graph.size[0]} ${graph.size[1]}`}
          className="h-auto w-full min-w-[56rem] lg:min-w-0"
          role="group"
          aria-label="Map of topics"
        >
          <g stroke="var(--ink-faint)">
            {graph.edges.map(([a, b, strength]) => {
              const from = byId.get(a);
              const to = byId.get(b);
              if (!from || !to) return null;
              const lit = active === a || active === b;
              return (
                <line
                  key={`${a}-${b}`}
                  x1={from.x}
                  y1={from.y - 7}
                  x2={to.x}
                  y2={to.y - 7}
                  stroke={lit ? "var(--gold)" : undefined}
                  strokeWidth={lit ? 1 + strength * 5 : 0.5 + strength * 2}
                  opacity={lit ? 0.9 : active ? 0.1 : 0.28}
                />
              );
            })}
          </g>
          {graph.topics.map((topic) => {
            const isActive = topic.id === active;
            const dim = active !== null && !isActive && !near.has(topic.id);
            return (
              <g
                key={topic.id}
                role="button"
                tabIndex={0}
                aria-label={`${topic.label}, ${topic.count} verses`}
                aria-pressed={topic.id === selected?.id}
                className="cursor-pointer transition-opacity"
                opacity={dim ? 0.35 : 1}
                onPointerEnter={() => setHovered(topic.id)}
                onPointerLeave={() => setHovered(null)}
                onClick={() => go({ topic: topic.id })}
                onKeyDown={(event) => {
                  if (event.key !== "Enter" && event.key !== " ") return;
                  event.preventDefault();
                  go({ topic: topic.id });
                }}
              >
                <rect
                  x={topic.x - Math.max(topic.r, topic.label.length * 3.7)}
                  y={topic.y - topic.r - 8}
                  width={2 * Math.max(topic.r, topic.label.length * 3.7)}
                  height={topic.r * 2 + 26}
                  fill="transparent"
                />
                <circle
                  cx={topic.x}
                  cy={topic.y - 7}
                  r={topic.r}
                  fill={isActive ? "var(--gold)" : near.has(topic.id) ? "var(--gold-soft)" : "var(--parchment-deep)"}
                  stroke={isActive || near.has(topic.id) ? "var(--gold-ink)" : "var(--ink-faint)"}
                  strokeWidth={topic.id === selected?.id ? 2.5 : 1}
                />
                <text
                  x={topic.x}
                  y={topic.y + topic.r + 7}
                  textAnchor="middle"
                  fontSize={13.5}
                  fontWeight={isActive ? 600 : 400}
                  fill="var(--ink)"
                  stroke="var(--parchment)"
                  strokeWidth={3}
                  paintOrder="stroke"
                >
                  {topic.label}
                </text>
              </g>
            );
          })}
        </svg>
      </div>

      <aside aria-live="polite" className="lg:border-l lg:border-rule lg:pl-8">
        {selected ? (
          <>
            <p className="font-display text-xl italic text-gold-ink">{selected.sanskrit}</p>
            <h2 className="mt-1 font-display text-4xl font-light text-ink">{selected.label}</h2>
            <p className="mt-3 text-pretty text-base leading-relaxed text-ink-soft">{selected.gloss}</p>

            <PanelHeading>Meets most often with</PanelHeading>
            <ul className="space-y-1">
              {neighboursOf(graph.edges, selected.id).map(({ id, shared }) => (
                <li key={id}>
                  <button
                    type="button"
                    onClick={() => go({ topic: id })}
                    onPointerEnter={() => setHovered(id)}
                    onPointerLeave={() => setHovered(null)}
                    className="flex min-h-9 w-full items-baseline justify-between gap-4 text-left text-base text-ink-soft transition-colors hover:text-gold-ink"
                  >
                    <span>{byId.get(id)?.label}</span>
                    <span className="text-sm tabular-nums text-ink-faint">{shared} verses</span>
                  </button>
                </li>
              ))}
            </ul>
            {neighboursOf(graph.edges, selected.id).length === 0 && (
              <p className="text-base text-ink-soft">No other topic shares enough verses with it.</p>
            )}

            <PanelHeading>
              Strongest of its {selected.count} verses
            </PanelHeading>
            <div className="flex flex-wrap gap-2">
              {selected.verses.map((verse) => (
                <Chip key={verse} label={`Verse ${verse}`} onClick={() => go({ view: "verses", verse })}>
                  {verse}
                </Chip>
              ))}
            </div>

            <button
              type="button"
              onClick={() => go({ view: "commentators" })}
              className="mt-7 block min-h-9 text-left text-base text-gold-ink underline decoration-gold-soft underline-offset-4 hover:decoration-gold"
            >
              Compare the five commentators on it
            </button>
            <AskLink question={`What does the Gita teach about ${selected.label.toLowerCase()}?`} />
            <button
              type="button"
              onClick={() => go({ topic: null })}
              className="mt-6 block min-h-9 text-sm text-ink-faint hover:text-gold-ink"
            >
              Show all topics
            </button>
          </>
        ) : (
          <>
            <h2 className="font-display text-2xl text-ink">Choose a topic</h2>
            {Object.entries(graph.groups).map(([group, name]) => (
              <div key={group}>
                <PanelHeading>{name}</PanelHeading>
                <ul className="flex flex-wrap gap-x-4 gap-y-1">
                  {graph.topics
                    .filter((topic) => topic.group === group)
                    .map((topic) => (
                      <li key={topic.id}>
                        <button
                          type="button"
                          onClick={() => go({ topic: topic.id })}
                          onPointerEnter={() => setHovered(topic.id)}
                          onPointerLeave={() => setHovered(null)}
                          className="min-h-8 text-base text-ink-soft transition-colors hover:text-gold-ink"
                        >
                          {topic.label}
                        </button>
                      </li>
                    ))}
                </ul>
              </div>
            ))}
          </>
        )}
      </aside>
    </div>
  );
}
