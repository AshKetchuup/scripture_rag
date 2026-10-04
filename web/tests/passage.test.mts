import assert from "node:assert/strict";
import { test } from "node:test";
import { splitPassage } from "../src/lib/passage.ts";

const SANSKRIT = "karmaṇyevādhikāraste mā phaleṣu kadācana .\nmā karmaphalaheturbhūrmā te saṅgo.astvakarmaṇi";
const chunk = (body: string) => ({ id: "BG2.47", chapter: 2, verse: 47, text: `BG2.47\n2\n47\n${body}` });

test("splits the Sanskrit verse from the commentary and drops the header and verse number", () => {
  const out = splitPassage(chunk(`${SANSKRIT} ||2-47||\n2.47 Te, your; adhikarah, right.`));
  assert.deepEqual(out, { sanskrit: SANSKRIT, commentary: "Te, your; adhikarah, right." });
});

test("later lines keep their own verse numbers", () => {
  const out = splitPassage(chunk(`${SANSKRIT} ||2-47||\n2.47 Thy right is to work only.\n2.47 कर्मणि in work?`));
  assert.equal(out.commentary, "Thy right is to work only.\n2.47 कर्मणि in work?");
});

test("a chunk with no recognisable verse line is shown whole", () => {
  const out = splitPassage(chunk("some unexpected layout\n2.47 Thy right."));
  assert.deepEqual(out, { sanskrit: "", commentary: "some unexpected layout\n2.47 Thy right." });
});

test("verse-number ranges are stripped and string chapter/verse still match the header", () => {
  const out = splitPassage({ id: "BG1.4", chapter: "1", verse: "4", text: "BG1.4\n1\n4\natra śūrā ||1-4||\n1.4-6 Here are heroes." });
  assert.deepEqual(out, { sanskrit: "atra śūrā", commentary: "Here are heroes." });
});
