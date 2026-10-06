# UI plan: Jnana web app

**Status: steps 1 and 2 of section 6 are built, plus items 13 and 14 of step 3 (citations).** Everything else is still plan. Scope is the
Next.js app in `web/`; the Streamlit `app/ui.py` is a throwaway and is left alone.

Step 1 (the two bugs and the copy):

- Markdown rendering for answers (`web/src/components/Answer.tsx`, `web/src/lib/markdown.ts`),
  with unfinished `**` closed while streaming and token updates batched per animation frame.
- Dash filter (`src/dashes.py`) wired into `generate_answer`, `generate_chat_answer_stream` and
  the chat fallback, with tests in `tests/` (`python -m pytest tests -q`).
- Copy from section 4, including removal of both landing side panels. Brand is spelled "Jnana"
  in the UI; Sanskrit terms inside content keep their diacritics.
- Not done on purpose: the system prompt (owner's call, see 1.2).

Step 2 (shell and composer, section 2 items 1 to 9):

- Header is 56px, a client component with `aria-current` on the right tab. On `/ask` it holds
  "New chat" and "Settings" (rendered into the header through a portal from `Chat`), and the nav
  is hidden below `sm` to make room. The in-page masthead is gone.
- Composer has an accessible name, a filled Ask button that becomes Stop while streaming, a
  "Jump to latest" button, and hides the "Shift + Enter" hint on touch devices
  (`pointer: coarse`).
- Auto-scroll follows the NEWEST LINE of the streaming answer, not the end of the document: the
  sources sit below the text, so following the document end showed the source cards and kept the
  text being written off screen. `Reply` renders a `data-stream-end` marker after the text while it
  is streaming; `Chat` scrolls it into view, and `scroll-padding` on `<html>` keeps it above the
  composer. The reader is "following" only while the marker is within 48px of where the page pins
  it. The threshold is small on purpose: every token re-pins the page, so a larger one makes the
  first mouse-wheel notch (about 100px) snap back and the reader cannot scroll away. Scrolling up,
  or down past the newest line (into the sources, or by opening a citation), leaves the stream and
  shows "Jump to latest". When the answer finishes the page stays at its last line.
- Stop aborts the request (`AbortController`), keeps the partial answer, and shows "Stopped."
- `dvh` via a flex column on `<body>` instead of `100vh`; `viewport-fit=cover`; safe-area insets
  on the header and the sides.
- Contrast: `--ink-faint` `#6b6152` (5.40:1), new `--gold-ink` `#86651d` (4.79:1) for gold text,
  placeholder and hint at full `ink-faint`.
- Measured in a browser at 390x844 after the change: header 57px, composer 87px, 144px always on
  screen (17%), against about 203px (24%) before.

Step 3, citations (section 2 items 13 and 14):

- `(2.47, Shankara)` in an answer becomes a button that opens the matching source card
  (`web/src/lib/citations.ts`, `web/src/lib/remarkCitations.ts`, `Answer.tsx`). It also accepts
  a range `(2.47-48, Shankara)`, several commentators `(2.47, Shankara and Sivananda)`, several
  citations `(2.47, Shankara; 18.66, Ramanuja)`, `[BG2.47 | Shankara]`, name first, verse only,
  and common honorifics. A citation is linked only if EVERY part resolves to a source retrieved
  for that answer; otherwise it stays as the plain text the model wrote, so a link never leads
  nowhere. Buttons appear while the answer is still streaming.
- Sources are cards (`Sources.tsx`): verse, commentator, a 3-line preview of the commentary,
  a 44px header with `aria-expanded` and `aria-controls`. Expanded, a card shows the Sanskrit
  verse (italic) and the full commentary in a bounded scroll area. `web/src/lib/passage.ts` splits
  a chunk into the two; all 3,576 chunks in the index have the layout it expects.
- `Reply.tsx` owns one answer and its sources, so a citation can open its card. Activating a
  citation opens that card, closes the others, moves focus to it and scrolls it into view. The
  scroll is instant, with `scroll-padding` on `<html>` keeping it clear of the header and
  composer. A smooth scroll was tried and dropped: its target went stale after the card expanded.
- Opening a citation while the answer is still streaming works: it leaves the stream (see
  auto-scroll above), so new tokens do not pull the page back.
- Two separate settings (`SettingsPanel.tsx`, saved on the device), switches with `role="switch"`:
  - **Sources below the answer**, on by default: the source cards under each answer.
  - **Citations in the text**, off by default. Off: citations are removed from the prose and the
    space before them goes too, so the answer reads cleanly (`stripCitations` in `citations.ts`).
    Anything shaped like a citation is removed, including a verse that was not retrieved; ordinary
    parentheses stay. A citation that is still being written is held back while streaming, so no
    half citation ever flashes. On: citations are buttons that open their card.
  - On with sources off: nothing to open, so citations show as plain text and the panel says why.
- Tests: `npm test` in `web/` (12 tests, `node:test`, no new dependencies) covers the citation
  parser and stripper (including that no prefix of a streaming answer shows half a citation), the
  passage splitter and the half-streamed-emphasis closer.
- Limits: a citation shape not listed above (for example "2.47 and 2.48, Shankara") is left as
  plain text. Only the formats the prompt asks for and a few likely drifts were tested; real
  Gemini output was not observed (no key in the build environment). No prompt change is needed:
  the existing `(chapter.verse, Commentator)` format is the primary one.

Known follow-up, not built: after Stop the browser disconnects, but from reading `app/chat.py`
the producer thread keeps generating until the provider finishes (`finally: await task`), so a
stopped answer still spends its quota. It needs a cancel flag checked between chunks. Not
measured.

Testing note: the browser checks (about 50 of them: scroll-follow, Stop, citations, the phone
layout) were run against a scripted model with a Playwright driver kept outside the repo. They are
not committed. Two real bugs in the scroll logic (following the document end, and a follow
threshold too large to scroll away from) were found only by a recorded demo and by tapping a
citation mid-stream; the first versions of those tests had passed.

Still open from section 2: items 10, 11, 12 and 15 to 17, and the desktop sources rail.

---

## 1. The two bugs

### 1.1 `**bold**` shows as literal asterisks

Cause: `Chat.tsx:224` prints the answer as plain text (`whitespace-pre-wrap`). The model
answers in Markdown and nothing in `web/` parses it. `*italic*`, `- lists` and `#` headings
break the same way. `package.json` has no Markdown library.

Fix:

- Render with `react-markdown`. No `rehype-raw`, so model output can never become DOM.
  Allow only `p strong em ul ol li blockquote`. Bold is `font-semibold text-ink` on the
  existing `text-ink-soft` body, so emphasis is weight plus colour.
- While streaming, a half-written `**Act` would show asterisks until the closing pair
  arrives. A small pure function drops an unclosed trailing `*` or `**` for the turn that
  is still streaming.
- Re-parse cost: memoise the answer component and batch token appends per animation frame.
  Today every token calls `setTurns` and re-maps the whole list.
- Prompt side (ownership note in 1.2): tell the model where bold belongs, or it will bold at
  random. Suggested: bold the one-sentence answer and each Sanskrit term the first time it is
  glossed; no headings, no bullet lists.

### 1.2 Em dashes

Why they appear: the system prompt is itself written with em dashes
(`embeddings.py:158, 171, 195, 198`) and en-dash ranges (`350–600`, line 186), and nothing
forbids them, so the model copies the house style. That is an inference, not a measurement.
A prompt rule lowers the rate but cannot guarantee zero, so there are three layers:

1. **Prompt.** Rewrite the prompt without em or en dashes and add one rule: "Never use em
   dashes or en dashes. Use a comma, colon, period or parentheses."
2. **Hard guarantee in code.** `strip_dashes()` plus a streaming wrapper in
   `src/embeddings.py`, applied inside `generate_answer` and `generate_chat_answer_stream`,
   so the CLI, `/ask` and `/chat/stream` all get it.
   - Em dash and spaced en dash become `, `. An en dash between digits becomes `-`
     (`2.47–48` to `2.47-48`).
   - A chunk can end on the whitespace that precedes a dash, so the wrapper holds a one-chunk
     tail. Unit tests: dash at chunk start, dash at chunk end, `, ,` collapsing.
   - The client sends earlier answers back as history, so filtered text also stops the model
     re-learning dashes from its own previous turns.
3. **UI strings.** Six user-facing em dashes in `web/src` (`Chat.tsx:63`, `Chat.tsx:236`,
   `BackendStatus.tsx:34`, `Sources.tsx:16`, `layout.tsx:20`, `path.ts:64`). The copy table in
   section 4 removes all of them. `path.ts:2` is a code comment.

Left alone on purpose: the Sources panel shows corpus commentary verbatim. That is quoted
scripture, not generated text, and altering it would be wrong.

Ownership: `AGENTS.md` puts the prompt in the owner's column. Layers 2 and 3 are plumbing.
For layer 1, hand over the exact lines, or apply them on request.

---

## 2. Layout problems found

Priority: P1 fix first, P2 next, P3 later.

| # | Problem | Evidence | Fix | P |
|---|---|---|---|---|
| 1 | Header highlights the wrong tab. "Path" always has the gold underline, so on `/ask` the active-looking tab is the one you are not on. | `Header.tsx:14-19`, classes hardcoded in a server component | Client nav with `usePathname`, `aria-current="page"` | 1 |
| 2 | The name appears three times before the first answer: header, an in-page masthead, and a "Jñāna" label above every answer. | `Chat.tsx:113-136`, `:222` | Delete the masthead. Move New and Settings into the header row on `/ask`. Drop the repeated labels, keep them `sr-only`. | 1 |
| 3 | Always-on chrome on a phone is about 203px of 844 (24%): sticky header 81 + sticky composer about 122. The masthead adds 143px more at the top of the thread. | `Header.tsx:6` `h-20`, `Composer.tsx:28-58` | Header 56px. Hide the "Shift + Enter" hint on touch devices (there is no Shift key). About 150px (18%). | 1 |
| 4 | `100vh` and `min-h-screen`. On mobile browsers `100vh` includes the area behind the URL bar. | `Chat.tsx:110`, `layout.tsx:28` | `dvh` (baseline-ui: never `h-screen`) | 1 |
| 5 | Smooth auto-scroll fires on every token, so you cannot scroll up to re-read while an answer streams. | `Chat.tsx:89-91` | Follow the stream only while within about 80px of the bottom. Otherwise show a "Jump to latest" button. | 1 |
| 6 | No way to stop a generation. `streamChat` accepts an `AbortSignal` but Chat never passes one, and New is disabled while streaming. | `api.ts:57`, `Chat.tsx:52` | Stop button replaces Ask while streaming. Keep the partial answer. | 1 |
| 7 | Composer textarea has no label, only a placeholder. The send button reads "…" while busy and is a faint uppercase word otherwise. | `Composer.tsx:30-46`, `:53` | `aria-label`. Filled Ask button. | 1 |
| 8 | Contrast. `--ink-faint` is 3.49:1 on parchment and is used 33 times, including body-size text. `--gold` as a text colour is 3.15:1 (14 uses). Placeholder (`/60`) is 1.97:1 and the hint (`/70`) 2.27:1. AA needs 4.5:1. | `globals.css:11-12` | `--ink-faint: #6b6152` (5.40:1). New `--gold-ink: #86651d` (4.79:1) for gold text; keep `--gold` for fills and rules. Placeholder at full `ink-faint`. | 1 |
| 9 | Safe-area padding is inert. Next's default viewport lacks `viewport-fit=cover`, so `env(safe-area-inset-bottom)` is 0 on iPhones. | `Composer.tsx:28`, no `viewport` export in `layout.tsx` | `export const viewport = { viewportFit: "cover" }` | 2 |
| 10 | Everything is an uppercase, 0.2em-tracked label: nav, "Asked", buttons, eyebrows, footer. When every element is a label none reads as one. | 15 uses of `tracking-widest-xs` | Keep for the nav and one eyebrow style. Sentence case elsewhere. | 2 |
| 11 | Settings panel is heavy for two options: 30px heading, five 48px squares, a paragraph. "Tune" is vague. "Perspectives" is used where the data is commentators. | `Chat.tsx:138-185` | Popover or sheet from a "Settings" button: segmented 1 to 5 "Commentators", switch "Show sources". | 2 |
| 12 | Errors print a raw exception (`ValueError: ...` from the backend) and offer no retry. | `Chat.tsx:238`, `chat.py:190` | Plain message, Retry button, raw text to `console.error` only. | 2 |
| 13 | Source rows are about 28px touch targets, have no `aria-controls`, and show nothing collapsed, so commentators cannot be compared without opening each. | `Sources.tsx:48-52` | Card per source: verse, commentator, 3-line preview (`line-clamp-3`), 44px minimum target. | 2 |
| 14 | Citations in the answer are plain text: `(2.47, Shankara)`. | rendered from the prompt format | Make them buttons that open and scroll to the matching source. This connects the answer to its evidence. | 2 |
| 15 | `/ask` has no `<h1>` and no title of its own (`"use client"` pages cannot export `metadata`). No Open Graph tags. | `ask/page.tsx`, `layout.tsx:19-23` | Server `page.tsx` that exports metadata and renders the client component. Add OG title and description. | 3 |
| 16 | Landing: four links to `/ask` outside the path list (nav, hero, two side panels). `BackendStatus` prints a developer instruction ("start it with uvicorn ...") to every visitor. | `page.tsx:21-49`, `:108-125`, `BackendStatus.tsx:31-38` | See 3.3 | 3 |
| 17 | Motion: 500ms fade on every turn, infinite pulse on status text. | `globals.css:95-111` | 200ms fade. Static status text with one pulsing dot. | 3 |

---

## 3. Proposed layout

### 3.1 Shell

Header 56px. Wordmark `Jnana` on the left. Nav: `Ask`, `Path`, and `Graph` only once the
backend reports a graph. On `/ask` the right side holds `New` and `Settings`. No page
masthead.

### 3.2 `/ask`

- Reading column stays at `max-w-reading` (44rem).
- From `lg` up, a 20rem right rail shows the sources for the answer you are reading
  (sticky). The verses sit beside the text that cites them. Below `lg`, sources stay under
  the answer as cards.
- The rail is a list of panels with tabs. Today it has one, "Sources". The graph becomes a
  second tab later (section 5).
- Thread: the user's question as the serif, left-ruled line; the answer below as rendered
  Markdown; no role labels.
- Composer: sticky, labelled, Ask while idle and Stop while streaming.
- Empty state: heading "Ask about the Gita", one line on what answers contain, the three
  existing example questions.

### 3.3 Landing

One job: get a question asked, or start the path.

- H1 stays "Walk the wisdom. / Return to yourself." (the owner's choice; it replaced an earlier
  proposal of "Jnana: explore Eastern wisdom").
- One sentence stating what it holds today (see decision 2).
- The composer sits in the hero and submits to `/ask?q=`.
- The path section stays. Numerals, Sanskrit names and the vertical thread are real
  structure because the stages are an ordered sequence. Only the copy changes.
- Delete both side panels. Move the "N passages indexed" status (the chunk count from `/health`) into the footer line. Show the
  "backend unreachable" instruction in development builds only.

### 3.4 Settings

Three controls: `Commentators` (1 to 5), `Sources below the answer` (on) and `Citations in the text`
(off). Built as step 3.
Saved on this device, as today. No "saved on this device" sentence.

---

## 4. Copy

No em dashes, no "not X but Y" lines, no poetry. Say what the thing is and does.

| Where | Current | Proposed |
|---|---|---|
| `<title>` (tab and hover), OG title | Jñāna — a quiet way through the Gita | Jnana |
| Landing H1 | Walk the wisdom. Return to yourself. | Kept as it was |
| Landing lead | Begin with the human question at the heart of the Gītā. Move through six clear stages... | Ask a question about the Bhagavad Gita. Each answer cites the verse and the commentator. |
| Landing eyebrow | Seven hundred verses · Eighteen chapters | 719 verses · 18 chapters · 5 commentators |
| Landing CTAs | Begin the path / Ask Jñāna / Enter the conversation / Reflect with Jñāna | One composer, one link: "Read it in six stages" |
| Path heading | One teaching, six returns. | Six stages through the Gita |
| Path hint | Choose a stage to open a guided conversation with Jñāna. | Each stage opens a question on that part of the text. |
| Path links | Begin here / Explore with Jñāna | Start here / Ask about this stage |
| Path stage V | ...which does Krishna call dearest — and what does he ask... | ...which does Krishna call dearest, and what does he ask... |
| Side panels | Your companion / A question to begin / "The Gītā begins at a moment of uncertainty, not certainty." | Removed |
| Footer | Grounded in the Bhagavad Gītā · answers cite chapter, verse, and commentator | Source: Bhagavad Gita, 719 verses, five English commentaries. |
| `/ask` empty heading | Ask, and the verse will answer. | Ask about the Gita |
| `/ask` empty body | Start with a question. Jñāna will bring together 3 perspectives and cite the passages it uses. | Answers draw on 3 commentators and cite each verse. |
| Composer placeholder | Ask of the Gītā… | Ask a question about the Gita |
| Loading | Gathering 3 perspectives… / Composing a grounded answer… | Searching the commentaries… / Writing the answer… |
| Answer error | No answer could be composed — the retrieved passages are still available in this conversation. | Could not generate an answer. The passages found are below. [Retry] |
| Network error | Could not reach the backend — {message} | Can't reach the server. Check your connection and retry. |
| Settings | Tune / Reading mode / Choose your perspectives / ... | Settings / Commentators / Sources below the answer / Citations in the text |
| Sources header | 3 perspectives consulted | Sources (3) |
| Missing verse label | — | Passage |
| Role labels | Asked / Jñāna | Removed (`sr-only` only) |

En dashes in chapter ranges ("Chapters 1–2") are correct typography and stay, unless the
dash rule is read as covering them, in which case use "Chapters 1 to 2".

---

## 5. Where the graph goes

`src/build_graph.py` and `src/graph_retrieval.py` are stubs, so no graph code is planned yet.
The layout reserves its place so adding it does not mean redoing the layout.

- **`/graph` page.** Whole-corpus explorer: 18 chapter nodes, 719 verse nodes, `CITES` edges
  from `docs/GRAPH_RETRIEVAL.md` 4.2, concept nodes later. Filter by chapter, commentator,
  concept. Selecting a node opens its verse with the five commentaries and an "Ask about this
  verse" link to `/ask?q=`.
- **`/ask` rail tab.** The subgraph of the verses that answer cited plus one hop of
  neighbours. Selecting a node scrolls to its source card.
- **Nav.** `Graph` appears only when `/health` reports it, so there is never a dead link or
  "coming soon" page.
- **Backend contract needed.** `GET /graph/overview` and `GET /graph?verse=BG2.47&hops=1`
  returning `{nodes: [{id, type, label, chapter}], edges: [{source, target, type, weight}]}`,
  matching the schema in `GRAPH_RETRIEVAL.md` 4.1.
- **Rendering.** About 900 nodes: use canvas, not SVG. Do not rely on colour alone to tell
  node types apart. Ship a list view of the same data for keyboard and screen-reader users.

---

## 6. Order of work

1. **Bugs (small, independent).** 1.1 Markdown rendering. 1.2 layers 2 and 3. Title and copy
   from section 4.
2. **Shell and composer.** Items 1 to 9 in section 2.
3. **Reading experience.** Items 10 to 14, including the right rail.
4. **Landing, metadata, motion.** Items 15 to 17.
5. **Graph.** After `build_graph.py` and the endpoint exist.
6. **Later, needs retrieval work.** Pick commentators by name instead of by count. The backend
   currently takes the first N distinct commentators by rank (`chat.py:47`), and a single
   `commentator` filter is what breaks comparison questions (`GRAPH_RETRIEVAL.md` 0.1).
   Fix the multi-value filter first.

Verification: `web/` has no tests, so each phase runs `npm run lint` and `npm run build`. For
Markdown and streaming, run the app against a stub SSE server that splits tokens mid-`**`, and
screenshot at 390x844 and 1280x800 with the preinstalled Chromium. Python side: a unit test for
`strip_dashes` (there is no `tests/` directory or pytest dependency yet). Retrieval and the eval
harness are untouched.

---

## 7. Decisions needed

1. **Spelling.** You wrote "Jnana". The app currently uses "Jñāna" in the wordmark, title and
   headings. Proposal: "Jnana" everywhere for the brand; keep IAST (Viṣāda, Mokṣa, guṇa) for
   Sanskrit terms inside content.
2. **Tagline vs corpus. Settled.** The owner kept "Walk the wisdom. Return to yourself." as the
   landing headline and chose "Jnana" alone for the tab title, so "explore Eastern wisdom" is not
   used anywhere in the app. The sentence under the headline still states the current scope
   (the Gita and five English commentaries).
3. **Prompt edits.** Layer 1 of 1.2 and the bold guidance in 1.1: you write them, or ask me to
   apply them.
4. **Commentator picker.** Worth doing before the graph, or after?

---

Skills source: https://github.com/ibelick/ui-skills
