import assert from "node:assert/strict";
import { test } from "node:test";
import { splitCitations, stripCitations } from "../src/lib/citations.ts";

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

const strips: [string, string][] = [
  ["Act fully (2.47, Shankara).", "Act fully."],
  ["work only (18.17-18, Sivananda). Next", "work only. Next"],
  ["you act (2.47, Shankara; 18.66, Ramanuja). Then", "you act. Then"],
  ["Do the work you owe, [BG2.47 | Shankara] and stop", "Do the work you owe, and stop"],
  ["as taught (Shankara, 2.47) here", "as taught here"],
  ["the verse (2.47) says", "the verse says"],
  ["word(2.47, Shankara)", "word"],
  ["a (2.47, Shankara) b (18.66, Ramanuja) c", "a b c"],
  ["end\n(2.47, Shankara)", "end\n"], // a newline before it is kept
  // citation-shaped, so removed, even though no such source was retrieved
  ["not retrieved (2.99, Shankara).", "not retrieved."],
  // not citations: left exactly as written
  ["(see below)", "(see below)"],
  ["(for example, 2 + 3)", "(for example, 2 + 3)"],
  ["(2.47, Krishna)", "(2.47, Krishna)"], // unknown commentator
  ["about (3.5 million) people", "about (3.5 million) people"],
  ["(1.5 times)", "(1.5 times)"],
  ["no brackets at all", "no brackets at all"],
  ["", ""],
];

test("citations are removed from the prose, with the space before them", () => {
  for (const [input, want] of strips) assert.equal(stripCitations(input), want, input);
});

test("a citation that is still being written is held back while streaming", () => {
  const held: [string, string][] = [
    ["Do it (18.17-18, Siv", "Do it"],
    ["Do it (18.2", "Do it"],
    ["Do it (", "Do it"],
    ["Do it [BG16.24 | Prab", "Do it"],
    ["Do it (2.47, Shankara and Sivan", "Do it"],
    ["Do it (2.47, Shankara)", "Do it"], // finished: removed as usual
  ];
  for (const [input, want] of held) assert.equal(stripCitations(input, { unfinished: true }), want, input);

  // ordinary parentheses that merely start like one are not held
  for (const kept of ["Do it (2 apples", "Do it (see", "Do it (Krishna says to"]) {
    assert.equal(stripCitations(kept, { unfinished: true }), kept, kept);
  }
  // without the flag nothing is held
  assert.equal(stripCitations("Do it (18.17-18, Siv"), "Do it (18.17-18, Siv");
});

test("no prefix of a streaming answer ever shows the start of a citation", () => {
  const answer =
    "**Act fully (18.2, Shankara).** Krishna says his claim is to the work only (18.17-18, Sivananda) (a pause).\n\n" +
    "Do the work you owe, [BG16.24 | Prabhupada] and stop (18.2, Shankara; 18.17, Sivananda). Done.";
  for (let n = 0; n <= answer.length; n++) {
    const out = stripCitations(answer.slice(0, n), { unfinished: true });
    assert.doesNotMatch(out, /[([]\s*(?:BG?)?\s*\d/i, `prefix ${n}: ${JSON.stringify(out)}`);
  }
  assert.ok(stripCitations(answer, { unfinished: true }).includes("(a pause)")); // the real parenthesis survives
});
