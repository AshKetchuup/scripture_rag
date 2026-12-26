"use client";

import { useMemo, useState } from "react";
import { linksOf, nearestVerse, ringAngles, type VerseLink } from "@/lib/graph";
import type { ViewProps } from "./GraphExplorer";
import { AskLink, Chip, FIELD, PanelHeading } from "./parts";

const FIRST_VERSE = "18.66";
const SIZE = 720;
const CENTRE = SIZE / 2;
const RING = 292;

function point(angle: number, radius: number): [number, number] {
  return [CENTRE + Math.cos(angle) * radius, CENTRE + Math.sin(angle) * radius];
}

/** Far apart, a link sweeps through the middle; between neighbours it stays by the rim. */
function curve(from: number, to: number): string {
  const [x1, y1] = point(from, RING);
  const [x2, y2] = point(to, RING);
  const apart = Math.abs(Math.atan2(Math.sin(from - to), Math.cos(from - to))) / Math.PI;
  const pull = 0.82 * (1 - apart) ** 1.6;
  const cx = CENTRE + ((x1 + x2) / 2 - CENTRE) * pull;
  const cy = CENTRE + ((y1 + y2) / 2 - CENTRE) * pull;
  return `M${x1.toFixed(1)} ${y1.toFixed(1)}Q${cx.toFixed(1)} ${cy.toFixed(1)} ${x2.toFixed(1)} ${y2.toFixed(1)}`;
}

export default function VersesView({ graph, place, go }: ViewProps) {
  const [by, setBy] = useState<string | null>(null);
  const [hovered, setHovered] = useState<string | null>(null);

  const verses = useMemo(() => new Map(graph.verses.map((verse) => [verse.ref, verse])), [graph]);
  const labels = useMemo(() => new Map(graph.topics.map((topic) => [topic.id, topic.label])), [graph]);
  const angles = useMemo(() => ringAngles(graph.verses.map((verse) => verse.ref)), [graph]);
  const chapters = useMemo(() => {
    const grouped = new Map<string, string[]>();
    for (const { ref } of graph.verses) {
      const chapter = ref.split(".")[0];
      grouped.set(chapter, [...(grouped.get(chapter) ?? []), ref]);
    }
    return [...grouped];
  }, [graph]);
  const drawn = useMemo(() => graph.links.filter((link) => by === null || by in link.quotes), [graph, by]);
  const degree = useMemo(() => {
    const count = new Map<string, number>();
    for (const { from, to } of drawn) for (const ref of [from, to]) count.set(ref, (count.get(ref) ?? 0) + 1);
    return count;
  }, [drawn]);
  const paths = useMemo(
    () => drawn.map((link) => ({ link, d: curve(angles.get(link.from) ?? 0, angles.get(link.to) ?? 0) })),
    [drawn, angles],
  );

  const verse = verses.get(place.verse ?? FIRST_VERSE) ?? graph.verses[0];
  const active = hovered ?? verse.ref;
  const [chapter] = verse.ref.split(".");
  const links = linksOf(graph.links, verse.ref, by);
  const lit = paths.filter(({ link }) => link.from === active || link.to === active);

  const verseAt = (event: React.PointerEvent<SVGSVGElement> | React.MouseEvent<SVGSVGElement>): string | null => {
    const box = event.currentTarget.getBoundingClientRect();
    const x = ((event.clientX - box.left) / box.width) * SIZE - CENTRE;
    const y = ((event.clientY - box.top) / box.height) * SIZE - CENTRE;
    const radius = Math.hypot(x, y);
    return radius > RING - 40 && radius < RING + 64 ? nearestVerse(angles, Math.atan2(y, x)) : null;
  };
  const [labelX, labelY] = point(angles.get(active) ?? 0, RING + 47);

  return (
    <>
      <div className="flex flex-wrap gap-2" role="group" aria-label="Links drawn by">
        {[[null, "Everyone"] as const, ...Object.entries(graph.commentators).map(([key, { name }]) => [key, name] as const)].map(
          ([key, name]) => (
            <button
              key={name}
              type="button"
              aria-pressed={by === key}
              onClick={() => setBy(key)}
              className={`min-h-9 border px-3 text-sm transition-colors ${
                by === key ? "border-gold bg-surface text-ink" : "border-rule text-ink-soft hover:border-gold"
              }`}
            >
              {name}{" "}
              <span className="tabular-nums text-ink-faint">
                {key === null ? graph.links.length : graph.links.filter((link) => key in link.quotes).length}
              </span>
            </button>
          ),
        )}
      </div>

      <div className="mt-4 grid gap-x-12 gap-y-8 lg:grid-cols-[minmax(0,1fr)_25rem]">
        <svg
          viewBox={`0 0 ${SIZE} ${SIZE}`}
          className={`mx-auto h-auto w-full max-w-[46rem] ${hovered ? "cursor-pointer" : ""}`}
          role="img"
          aria-label={`Ring of ${graph.verses.length} verses with ${drawn.length} links. Use the chapter and verse menus to choose one.`}
          onPointerMove={(event) => setHovered(verseAt(event))}
          onPointerLeave={() => setHovered(null)}
          onClick={(event) => {
            const ref = verseAt(event);
            if (ref) go({ verse: ref });
          }}
        >
          <g fill="none" stroke="var(--ink-faint)" strokeWidth={0.8} opacity={0.3}>
            {paths.map(({ link, d }) => (
              <path key={`${link.from}-${link.to}`} d={d} />
            ))}
          </g>
          <g fill="none" stroke="var(--gold)" strokeWidth={2}>
            {lit.map(({ link, d }) => (
              <path key={`${link.from}-${link.to}`} d={d} />
            ))}
          </g>
          {graph.verses.map(({ ref }) => {
            const angle = angles.get(ref) ?? 0;
            const [x1, y1] = point(angle, RING + 3);
            const [x2, y2] = point(angle, RING + 7 + 4 * Math.sqrt(degree.get(ref) ?? 0));
            const isActive = ref === active;
            return (
              <line
                key={ref}
                x1={x1}
                y1={y1}
                x2={x2}
                y2={y2}
                stroke={isActive ? "var(--gold-ink)" : degree.has(ref) ? "var(--ink-soft)" : "var(--gold-soft)"}
                strokeWidth={isActive ? 4 : 1.5}
              />
            );
          })}
          {chapters.map(([number, refs]) => {
            const middle = ((angles.get(refs[0]) ?? 0) + (angles.get(refs[refs.length - 1]) ?? 0)) / 2;
            const [x, y] = point(middle, RING - 14);
            return (
              <text
                key={number}
                x={x}
                y={y}
                textAnchor="middle"
                dominantBaseline="central"
                fontSize={15}
                fontWeight={number === chapter ? 600 : 400}
                fill="var(--ink)"
                stroke="var(--parchment)"
                strokeWidth={4}
                paintOrder="stroke"
              >
                {number}
              </text>
            );
          })}
          <text
            x={labelX}
            y={labelY}
            textAnchor="middle"
            dominantBaseline="central"
            fontSize={17}
            fontWeight={600}
            fill="var(--gold-ink)"
            stroke="var(--parchment)"
            strokeWidth={5}
            paintOrder="stroke"
          >
            {active}
          </text>
        </svg>

        <aside className="lg:border-l lg:border-rule lg:pl-8">
          <div className="flex gap-4 text-sm text-ink-faint">
            <label className="flex items-center gap-2">
              Chapter
              <select className={FIELD} value={chapter} onChange={(event) => go({ verse: `${event.target.value}.1` })}>
                {chapters.map(([number]) => (
                  <option key={number}>{number}</option>
                ))}
              </select>
            </label>
            <label className="flex items-center gap-2">
              Verse
              <select className={FIELD} value={verse.ref} onChange={(event) => go({ verse: event.target.value })}>
                {chapters
                  .find(([number]) => number === chapter)?.[1]
                  .map((ref) => (
                    <option key={ref} value={ref}>
                      {ref.split(".")[1]}
                    </option>
                  ))}
              </select>
            </label>
          </div>

          <h2 className="mt-6 font-display text-4xl font-light lining-nums text-ink">{verse.ref}</h2>
          <p className="mt-3 whitespace-pre-line font-display text-lg italic leading-snug text-ink">{verse.sanskrit}</p>
          <p className="mt-3 text-pretty text-base leading-relaxed text-ink-soft">{verse.english}</p>
          {verse.topics.length > 0 && (
            <div className="mt-4 flex flex-wrap gap-2">
              {verse.topics.map((id) => (
                <Chip key={id} onClick={() => go({ view: "topics", topic: id })}>
                  {labels.get(id)}
                </Chip>
              ))}
            </div>
          )}

          <LinkList title="Points to" links={links.out} other="to" graph={graph} go={go} by={by} />
          <LinkList title="Pointed to from" links={links.in} other="from" graph={graph} go={go} by={by} />
          {links.out.length + links.in.length === 0 && (
            <p className="mt-7 text-base text-ink-soft">
              {by ? graph.commentators[by].name : "No commentator"} {by ? "draws no link" : "links this verse"}{" "}
              {by ? "here." : "to another."}
            </p>
          )}
          {links.out.length + links.in.length > 0 && (
            <AskLink question={`Which other verses do the commentators connect ${verse.ref} to, and why?`} />
          )}
        </aside>
      </div>
    </>
  );
}

function LinkList({
  title,
  links,
  other,
  graph,
  go,
  by,
}: {
  title: string;
  links: VerseLink[];
  other: "from" | "to";
  graph: ViewProps["graph"];
  go: ViewProps["go"];
  by: string | null;
}) {
  if (links.length === 0) return null;
  return (
    <>
      <PanelHeading>
        {title} ({links.length})
      </PanelHeading>
      <ul className="max-h-[26rem] space-y-5 overflow-y-auto pr-2">
        {links.map((link) => (
          <li key={`${link.from}-${link.to}`}>
            <button
              type="button"
              onClick={() => go({ verse: link[other] })}
              className="min-h-8 font-display text-xl lining-nums text-gold-ink underline decoration-gold-soft underline-offset-4 hover:decoration-gold"
            >
              {link[other]}
            </button>
            {Object.entries(link.quotes)
              .filter(([key]) => by === null || key === by)
              .map(([key, quote]) => (
                <p key={key} className="mt-1 text-pretty text-sm leading-relaxed text-ink-soft">
                  <span className="font-medium text-ink">{graph.commentators[key].name}</span>{" "}
                  {link.kind === "SEE_ALSO" ? `discusses ${link.from} together with ${link.to}.` : `on ${link.from}: … ${quote}`}
                </p>
              ))}
          </li>
        ))}
      </ul>
    </>
  );
}
