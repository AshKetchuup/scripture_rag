"use client";

import { useState } from "react";
import type { ViewProps } from "./GraphExplorer";
import { AskLink, TopicSelect } from "./parts";

const FIRST_TOPIC = "surrender";

export default function VoicesView({ graph, place, go }: ViewProps) {
  const topic =
    graph.topics.find((candidate) => candidate.id === place.topic) ??
    graph.topics.find((candidate) => candidate.id === FIRST_TOPIC) ??
    graph.topics[0];
  const [picked, setPicked] = useState<string | null>(null);
  const reading = topic.readings.find(({ verse }) => verse === picked) ?? topic.readings[0];
  const english = graph.verses.find((verse) => verse.ref === reading?.verse)?.english;

  const rows = Object.entries(graph.commentators).map(([key, commentator]) => {
    const voice = topic.voices[key];
    return { key, name: commentator.name, voice, share: voice.verses / commentator.verses };
  });
  const widest = Math.max(...rows.map((row) => row.share), 0.01);

  return (
    <div className="max-w-6xl">
      <TopicSelect graph={graph} value={topic.id} onChange={(id) => go({ topic: id })} />
      <h2 className="mt-8 font-display text-4xl font-light text-ink">
        {topic.label} <span className="italic text-gold-ink">{topic.sanskrit}</span>
      </h2>
      <p className="mt-2 text-base text-ink-soft">{topic.gloss}</p>

      <h3 className="mt-10 font-display text-2xl text-ink">The words each one uses</h3>
      <ul className="mt-4 divide-y divide-rule border-y border-rule">
        {rows.map(({ key, name, voice, share }) => (
          <li key={key} className="grid gap-x-8 gap-y-2 py-4 md:grid-cols-[9rem_15rem_minmax(0,1fr)] md:items-center">
            <span className="text-base font-medium text-ink">{name}</span>
            <span className="flex items-center gap-3">
              <span aria-hidden className="h-2.5 w-28 shrink-0 bg-parchment-deep">
                <span className="block h-full rounded-r bg-gold" style={{ width: `${(share / widest) * 100}%` }} />
              </span>
              <span className="text-sm tabular-nums text-ink-soft">
                {share > 0 && share < 0.01 ? "under 1" : Math.round(share * 100)}% of verses
              </span>
            </span>
            <span className="flex flex-wrap gap-x-5 gap-y-1 text-base text-ink-soft">
              {voice.words.length === 0 && "Does not name it."}
              {voice.words.map(([word, times]) => (
                <span key={word} className="whitespace-nowrap">
                  {word} <span className="text-sm tabular-nums text-ink-faint">{times}</span>
                </span>
              ))}
            </span>
          </li>
        ))}
      </ul>

      {reading && (
        <>
          <div className="mt-12 flex flex-wrap items-center gap-x-6 gap-y-3">
            <h3 className="font-display text-2xl text-ink">The same verse, five readings</h3>
            <div className="flex gap-2" role="group" aria-label="Verse">
              {topic.readings.map(({ verse }) => (
                <button
                  key={verse}
                  type="button"
                  aria-pressed={verse === reading.verse}
                  onClick={() => setPicked(verse)}
                  className={`min-h-9 border px-3 text-sm tabular-nums transition-colors ${
                    verse === reading.verse ? "border-gold bg-surface text-ink" : "border-rule text-ink-soft hover:border-gold"
                  }`}
                >
                  {verse}
                </button>
              ))}
            </div>
          </div>
          <p className="mt-4 max-w-reading text-pretty font-display text-xl leading-snug text-ink">
            {english}{" "}
            <button
              type="button"
              onClick={() => go({ view: "verses", verse: reading.verse })}
              className="whitespace-nowrap font-sans text-sm text-gold-ink underline decoration-gold-soft underline-offset-4 hover:decoration-gold"
            >
              See what {reading.verse} links to
            </button>
          </p>
          <dl className="mt-6 grid gap-x-10 gap-y-7 md:grid-cols-2">
            {rows.map(({ key, name }) => {
              const quote = reading.quotes[key];
              return (
                <div key={key}>
                  <dt className="text-sm font-medium text-ink">{name}</dt>
                  <dd className="mt-1 text-pretty text-base leading-relaxed text-ink-soft">
                    {quote ? (
                      <>
                        {quote[0]}
                        <mark className="bg-gold-soft text-ink">{quote[1]}</mark>
                        {quote[2]}
                      </>
                    ) : (
                      <span className="text-ink-faint">Does not name it on this verse.</span>
                    )}
                  </dd>
                </div>
              );
            })}
          </dl>
        </>
      )}
      <AskLink question={`How do the commentators differ on ${topic.label.toLowerCase()}?`} />
    </div>
  );
}
