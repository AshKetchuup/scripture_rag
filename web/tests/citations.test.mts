import assert from "node:assert/strict";
import { test } from "node:test";
import { splitCitations } from "../src/lib/citations.ts";

const src = (id: string, chapter: number | string, verse: number | string, commentator: string) => ({
  id, chapter, verse, commentator, distance: null, text: "",
});

const sources = [
  src("BG2.47::sankar", 2, 47, "sankar"), // 0
  src("BG2.47::siva", 2, 47, "siva"), // 1
  src("BG18.66::raman", 18, 66, "raman"), // 2
  src("BG2.48::prabhu", "2", "48", "prabhu"), // 3: the API may send numbers as strings
];

/** Cites as `<label#index>`, plain text as written. */
const show = (text: string) =>
  splitCitations(text, sources)
    .map((s) => (s.type === "cite" ? `<${s.label}#${s.source}>` : s.value))
    .join("");

const resolves: [string, string][] = [
  ["(2.47, Shankara)", "<2.47 Shankara#0>"],
  ["Act. (2.47, Sivananda) Then more.", "Act. <2.47 Sivananda#1> Then more."],
  ["(2.47-48, Shankara)", "<2.47-48 Shankara#0>"],
  ["(2.47-48, Prabhupada)", "<2.47-48 Prabhupada#3>"], // a range matches a source inside it
  ["(2.47, Shankara and Sivananda)", "<2.47 Shankara#0> <2.47 Sivananda#1>"],
  ["(2.47, Shankara, Sivananda)", "<2.47 Shankara#0> <2.47 Sivananda#1>"],
  ["(2.47, Shankara; 18.66, Ramanuja)", "<2.47 Shankara#0> <18.66 Ramanuja#2>"],
  ["[BG2.47 | Shankara]", "<2.47 Shankara#0>"],
  ["(Shankara, 2.47)", "<2.47 Shankara#0>"],
  ["(BG18.66::raman)", "<18.66 Ramanuja#2>"],
  ["(2.47)", "<2.47#0>"], // verse only: the first source for that verse
  ["(2.47, Adi Shankaracharya)", "<2.47 Shankara#0>"],
  ["(2.47, Swami Sivananda)", "<2.47 Sivananda#1>"],
  ["(2.47, shankara)", "<2.47 Shankara#0>"],
  ["two (2.47, Shankara) in (18.66, Ramanuja) one line", "two <2.47 Shankara#0> in <18.66 Ramanuja#2> one line"],
];

const staysText = [
  "(2.99, Shankara)", // verse not among the sources
  "(2.47, Ramanuja)", // right verse, that commentator was not retrieved
  "(2.47, Shankara and Ramanuja)", // one part unresolved: the whole thing is left alone
  "(2.47, Krishna)",
  "(see below)",
  "(for example, 2 + 3)",
  "(2.47-40, Shankara)", // backwards range
  "no citation here",
  "",
];

test("citations that match a retrieved source become links", () => {
  for (const [input, want] of resolves) assert.equal(show(input), want, input);
});

test("anything that does not match a retrieved source is left as written", () => {
  for (const input of staysText) assert.equal(show(input), input, input);
});

test("with no sources nothing is linked", () => {
  assert.deepEqual(splitCitations("(2.47, Shankara)", []), [{ type: "text", value: "(2.47, Shankara)" }]);
});
