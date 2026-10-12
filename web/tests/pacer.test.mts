import assert from "node:assert/strict";
import { test } from "node:test";
import { TextPacer } from "../src/lib/pacer.ts";

test("releases text at the configured rate, not all at once", () => {
  const pacer = new TextPacer(10);
  pacer.push("abcdefghijklmnopqrst");
  assert.equal(pacer.tick(0), "");
  assert.equal(pacer.tick(500), "abcde");
  assert.equal(pacer.tick(1000), "fghij");
  assert.equal(pacer.pending, 10);
});

test("fractional characters carry over between ticks", () => {
  const pacer = new TextPacer(10);
  pacer.push("abcdef");
  pacer.tick(0);
  assert.equal(pacer.tick(50), "");
  assert.equal(pacer.tick(100), "a");
  assert.equal(pacer.tick(300), "bc");
});

test("a late arrival after idling is not released as a burst", () => {
  const pacer = new TextPacer(10);
  pacer.push("ab");
  pacer.tick(0);
  assert.equal(pacer.tick(1000), "ab");
  assert.equal(pacer.tick(5000), "");
  pacer.push("cdefghij");
  assert.equal(pacer.tick(9000), "");
  assert.equal(pacer.tick(9200), "cd");
});

test("clear discards unrevealed text", () => {
  const pacer = new TextPacer(10);
  pacer.push("abc");
  pacer.clear();
  assert.equal(pacer.pending, 0);
  assert.equal(pacer.tick(1000), "");
});
