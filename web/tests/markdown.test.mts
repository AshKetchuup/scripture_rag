import assert from "node:assert/strict";
import { test } from "node:test";
import { closeOpenEmphasis as close } from "../src/lib/markdown.ts";

const cases: [string, string][] = [
  ["**Act fully, and let", "**Act fully, and let**"],
  ["**Act fully, and let ", "**Act fully, and let** "], // the closer hugs the last word
  ["**Act fully**", "**Act fully**"],
  ["**Act fully*", "**Act fully**"], // half of the closer has arrived
  ["Hello **", "Hello "], // an opener with nothing after it is cut, not closed
  ["Hello *", "Hello "],
  ["Hello **wor", "Hello **wor**"],
  ["*one* and **two", "*one* and **two**"],
  ["**a *b", "**a *b***"],
  ["* item one\n* item two", "* item one\n* item two"], // list bullets are not emphasis
  ["a * b", "a * b"],
  ["2 * 3 * 4", "2 * 3 * 4"],
  ["snake\\*case", "snake\\*case"],
  ["***bold italic", "***bold italic***"],
  ["para one.\n\n**Second para starts", "para one.\n\n**Second para starts**"],
  ["", ""],
];

test("a half-streamed answer is closed so asterisks never show", () => {
  for (const [input, want] of cases) assert.equal(close(input), want, JSON.stringify(input));
});

test("every prefix of a realistic answer ends with balanced bold markers", () => {
  const answer =
    "**Act fully, and let go of the outcome.** Krishna tells Arjuna that *his claim* is to the work (2.47, Shankara). Then **\"you\"** again.";
  for (let n = 0; n <= answer.length; n++) {
    const out = close(answer.slice(0, n));
    assert.equal((out.match(/\*\*/g) ?? []).length % 2, 0, JSON.stringify(out));
  }
});
