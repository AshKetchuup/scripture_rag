"use client";

import { useSearchParams } from "next/navigation";
import { useCallback, useEffect, useMemo, useState } from "react";
import { type GraphData, type Place, placeHref, readPlace, type View } from "@/lib/graph";
import TopicsView from "./TopicsView";
import VersesView from "./VersesView";
import VoicesView from "./VoicesView";

const TABS: { view: View; label: string; about: string }[] = [
  {
    view: "topics",
    label: "Topics",
    about: "A line joins two ideas that meet in more verses than chance would give. A bigger circle is found in more verses.",
  },
  {
    view: "commentators",
    label: "Commentators",
    about:
      "One idea in five voices. Shankara, Ramanuja and Abhinavagupta wrote in Sanskrit, so the words counted for them are their English translators’.",
  },
  {
    view: "verses",
    label: "Verses",
    about: "Every verse of the Gita on one ring, by chapter. A line is a commentator on one verse pointing to another.",
  },
];

export interface ViewProps {
  graph: GraphData;
  place: Place;
  go: (next: Partial<Place>) => void;
}

export default function GraphExplorer() {
  const params = useSearchParams();
  const place = useMemo(() => readPlace(params), [params]);
  const [graph, setGraph] = useState<GraphData | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    // Loaded on demand: it is the size of a photograph, and no other page needs it.
    import("@/data/graph.json")
      .then((module) => setGraph(module.default as unknown as GraphData))
      .catch(() => setFailed(true));
  }, []);

  const go = useCallback(
    // Next keeps useSearchParams in step with pushState, so Back walks through what was looked at.
    (next: Partial<Place>) => window.history.pushState(null, "", placeHref({ ...place, ...next })),
    [place],
  );

  const tab = TABS.find((candidate) => candidate.view === place.view) ?? TABS[0];

  return (
    <>
      <div role="tablist" aria-label="Views" className="mt-8 flex gap-7 border-b border-rule sm:gap-10">
        {TABS.map(({ view, label }) => (
          <button
            key={view}
            type="button"
            role="tab"
            id={`tab-${view}`}
            aria-selected={view === place.view}
            aria-controls="graph-view"
            onClick={() => go({ view })}
            className={`-mb-px min-h-11 border-b-2 text-base transition-colors ${
              view === place.view ? "border-gold text-ink" : "border-transparent text-ink-faint hover:text-gold-ink"
            }`}
          >
            {label}
          </button>
        ))}
      </div>
      <section id="graph-view" role="tabpanel" aria-labelledby={`tab-${tab.view}`} className="pt-5">
        <p className="max-w-reading text-pretty text-base leading-relaxed text-ink-soft">{tab.about}</p>
        <div className="mt-6">
          {failed && <p className="text-ink-soft">The graph did not load. Reload the page to try again.</p>}
          {!graph && !failed && <p className="animate-pulse-soft font-display text-xl text-ink-faint">Loading…</p>}
          {graph && place.view === "topics" && <TopicsView graph={graph} place={place} go={go} />}
          {graph && place.view === "commentators" && <VoicesView graph={graph} place={place} go={go} />}
          {graph && place.view === "verses" && <VersesView graph={graph} place={place} go={go} />}
        </div>
      </section>
    </>
  );
}
