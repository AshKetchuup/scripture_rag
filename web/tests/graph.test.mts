import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { type GraphData, linksOf, nearestVerse, neighboursOf, placeHref, readPlace, ringAngles } from "../src/lib/graph.ts";

const graph = JSON.parse(readFileSync(new URL("../src/data/graph.json", import.meta.url), "utf8")) as GraphData;

test("a place survives the trip through its URL", () => {
  for (const place of [
    { view: "topics", topic: null, verse: null },
    { view: "commentators", topic: "anger", verse: null },
    { view: "verses", topic: "anger", verse: "18.66" },
  ] as const) {
    assert.deepEqual(readPlace(new URL(placeHref(place), "http://x").searchParams), place);
  }
});

test("a verse alone opens the verses view, and an unknown view falls back to topics", () => {
  assert.equal(readPlace(new URLSearchParams("verse=2.47")).view, "verses");
  assert.equal(readPlace(new URLSearchParams("view=nope")).view, "topics");
});

test("every edge, link and topic verse points at something that exists", () => {
  const topics = new Set(graph.topics.map((topic) => topic.id));
  const verses = new Set(graph.verses.map((verse) => verse.ref));
  assert.equal(verses.size, 719);
  for (const [a, b] of graph.edges) assert.ok(topics.has(a) && topics.has(b));
  for (const link of graph.links) assert.ok(verses.has(link.from) && verses.has(link.to));
  for (const topic of graph.topics) for (const ref of topic.verses) assert.ok(verses.has(ref));
});

test("neighbours are found from either end, most shared verses first", () => {
  const edges: GraphData["edges"] = [["a", "b", 0.2, 5], ["c", "a", 0.6, 9]];
  assert.deepEqual(neighboursOf(edges, "a"), [{ id: "c", shared: 9 }, { id: "b", shared: 5 }]);
});

test("links can be limited to one commentator", () => {
  const all = linksOf(graph.links, "18.46");
  const raman = linksOf(graph.links, "18.46", "raman");
  assert.ok(raman.in.length > 0 && raman.in.length <= all.in.length);
  assert.ok(raman.in.every((link) => "raman" in link.quotes));
});

test("the ring starts at the top, runs clockwise and finds the verse pointed at", () => {
  const refs = graph.verses.map((verse) => verse.ref);
  const angles = ringAngles(refs);
  assert.ok(Math.abs((angles.get("1.1") ?? 0) + Math.PI / 2) < 0.05);
  for (const ref of ["1.1", "2.47", "18.78"]) assert.equal(nearestVerse(angles, angles.get(ref) ?? 0), ref);
});
