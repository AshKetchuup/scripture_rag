# Roadmap: Skills, Not Slop — 3-Month Intern Plan

<aside>
🎯

**The one rule that governs everything below:** *Never let AI be the only thing that understands your code.* If you couldn't re-implement it or explain it line-by-line, you didn't learn it — you rented it. Use OpenCode for **leverage** and your own hands for **compounding skill**.

</aside>

## Your positioning in one sentence

You're aiming at the **AI-engineering lane** at top funds (Millennium AI engineering, BAM, Marshall Wace) — Python-heavy ML/LLM systems, *not* core low-latency C++ quant dev. Your profile is a clean three-part story:

1. **FundApps internship** — real production platform / distributed-systems experience. The anchor (finishes with the internship, not before).
2. **Elite AI-engineering flagship (Option A)** — a rigorously-engineered, measured, deployed RAG chatbot. *The main event.*
3. **LOB matching engine** — already built in C++/C#; perfected and deployed against live Binance data. Your systems / quant-adjacent signal.

Underneath all three: **DSA + interview problem-solving**, steady from now.

<aside>
🗓️

**The deadline that governs the schedule:** everything on your CV except the FundApps project must be **finished, deployed, and written up by the start of September**. September is then **pure interview preparation** — mocks, system design, applications.

</aside>

<aside>
⚖️

**No probability track.** Focus is DSA, AI-engineering depth, systems design, and interview problem-solving. Don't force one project to be both your AI flagship and your quant-dev proof — keep them distinct.

</aside>

---

## The slop vs. skill framework

OpenCode is the fastest way to *ship*, but shipping isn't *learning*. The resolution isn't "never use AI" — it's knowing which mode you're in.

| Do it BY HAND (independently) | Delegate to OPENCODE |
| --- | --- |
| The concept is new **and** foundational | You already understand the pattern cold |
| It's a core CS / AI / systems primitive | It's boilerplate, glue, or plumbing |
| Understanding the internals *is* the point | You're exploring an unfamiliar API surface |
| It'll show up in an interview | Scaffolding tests, fixtures, refactors, UI |
| Debugging teaches you the system | Repetitive transforms (e.g. JSON/data munging) |

<aside>
⌨️

**Maximise code written, minimise slop — the weekly discipline:** the *brains* (chunking, retrieval, rerank, eval harness, agent orchestration, the LOB core) you write **by hand**; the *plumbing* (UI, scaffolding, ingestion glue, deploy config) you delegate — then read it. Every week: (1) hit your by-hand code target, (2) pass one **explain-back test** on something OpenCode wrote.

</aside>

---

## Part 1 — The main event: elite AI-engineering flagship (Option A)

A **scripture RAG chatbot** (start with the Bhagavad Gita) — not a learning app, just an expert chatbot. It's CV farming, real AI-engineering learning, and keeps your knowledge sharp all at once.

<aside>
🚀

**What makes it *elite* rather than a toy:** almost everyone can wire up a RAG. Almost nobody builds **evaluation + observability + a measured iteration loop**. That gap *is* your differentiator — it's exactly what production AI engineers do and what an AI-eng interviewer is trained to look for.

</aside>

**The spine of the whole project:**

> golden eval set → measure baseline → change one thing → measure again → keep the table.
> 

### Build by hand (this is the learning)

- **Verse-aware chunking** — chunk on verse/shloka boundaries with metadata (book / chapter / verse / translation), not arbitrary token windows.
- **Hybrid retrieval** — dense embeddings **+ BM25/keyword**. Scripture is full of specific names, Sanskrit terms, and verse refs where keyword search wins.
- **Reranking** — retrieve top ~20, rerank to top ~5 with a cross-encoder (bge-reranker / Cohere Rerank).
- **Eval harness** — RAGAS + a frozen **golden set (question → expected passage)**. Track **recall@k, MRR, faithfulness, citation accuracy**.
- **Agentic retrieval** — the bot decides its retrieval strategy and does multi-hop lookups for cross-references.
- **Faithfulness guardrails** — grounded generation with chapter:verse citations; says "that's not in my texts" instead of hallucinating.
- **Serving-system rigor** — measure **p50/p99 latency per stage**, load-test for **throughput/QPS**, optimise with async, batching, streaming, semantic caching.

### Delegate to OpenCode

- Chat UI + API scaffolding, data parsing / ingestion glue, deployment config, observability wiring, prompt-template scaffolds.

### Recommended stack

- **Ingestion:** parse → verse-level chunks + metadata. **Embeddings:** `text-embedding-3-large` or `bge-large`/`e5`. **Store:** Chroma or pgvector. **Retrieval:** hybrid → rerank. **Generation:** a strong hosted model (nail quality first). **Framework:** LlamaIndex. **Eval:** RAGAS. **Observability:** Langfuse / Arize Phoenix. **App:** FastAPI backend + light frontend.

<aside>
🏆

**Scope discipline:** start with the **Bhagavad Gita only** (~700 verses, rich commentary, dense cross-references, multiple translations). Ship ugly-but-working first, quality after. Expand the corpus only if ahead of schedule.

</aside>

**Stretch differentiator:** a **knowledge graph** over entities/cross-references ("GraphRAG") — only if you're ahead.

**Your CV one-liner (build toward it):**

> *"Built and deployed a retrieval-augmented scripture chatbot. Engineered a hybrid + reranked retrieval pipeline, improving recall@5 from 0.6 → 0.88 (measured on a 150-question golden set via RAGAS), with agentic multi-hop retrieval, citation-grounded answers, and full tracing + cost/latency observability (p50/p99)."*
> 

---

## Part 2 — On the job (Platform / Tenant Catalog / Blueprints)

The anchor of your CV. Mine it for **AWS + Python + systems-design** stories. Anchor to the [Platform Python coding guide](https://app.notion.com/p/122523673a3b8034bbd7f0501ea8ccce?pvs=21) and the [Tenant Catalog overview](https://app.notion.com/p/10a523673a3b806bbbddd189b1be5d9d?pvs=21); blueprints are being actively designed in the [Blueprint schema & form rendering PADR](https://app.notion.com/p/38f523673a3b80c886b5df42afe553a6?pvs=21).

- **Python, deeply** — type hints, dataclasses/pydantic, generators, context managers. *Fluent Python* alongside the codebase.
- **Testing as a first-class skill** — `pytest`, fixtures, `assertpy`. Write the test *before* asking OpenCode for the implementation.
- **Schema & data modeling** — master the verbose/terse merge model (default template → tenant template → overrides → verbosifier).
- **AWS the TC way** — DynamoDB single-table modeling, Lambda, `boto3`, EventBridge, step-function fan-out.
- **System design in miniature** — trace one changeset end-to-end (UI form → changeset → validators → central write → verbosifier → per-tenant Dynamo → SVM plan).
- **Delegate:** CRUD boilerplate, JSON drudgery, test scaffolding, Terraform, the [Tenant Catalog CLI](https://app.notion.com/p/206523673a3b80e8a372f1d9d083c907?pvs=21) bulk-update slice.

<aside>
🎯

**On-the-job goal:** ship *one blueprint end-to-end* you fully understand — "I owned a schema-driven config feature in a multi-tenant system."

</aside>

---

## Part 3 — LOB matching engine: perfect + deploy

Already built in **C++/C#** — now make it *proper* and *live*.

- **Perfect the core:** clean up price-time priority; defend the data structure (sorted map of price levels, each a FIFO queue; O(1) best bid/ask, O(log n) inserts).
- **Order types:** limit, market, cancel, modify/amend, IOC/FOK. Emit fills + book updates as an event stream.
- **Connect to Binance:** consume the **L2 / depth WebSocket feed**, normalise to an ordered event stream; handle snapshot + incremental recovery.
- **Prove correctness:** deterministic replay + invariants (never a crossed book, quantity conserved).
- **Measure:** throughput (orders/sec) + per-order latency **p50/p99**. Numbers + architecture diagram in the README.
- **Defend it:** pass the explain-back test on the AI-written C++.

---

## Part 4 — Problem-solving & fundamentals (no probability)

Three layers, each trained differently. Don't confuse them — LeetCode alone is *not* problem-solving.

### Layer 1 — DSA (the interview gate)

- **Pattern-based, daily** — **NeetCode 150** as the spine; re-derive every solution cold; log misses to Anki and re-solve 3 days later.
- LeetCode trains *recognition once the pattern is named*. Necessary, but not sufficient → Layer 2.

### Layer 2 — Real problem-solving (beyond LeetCode)

- **Codeforces** — occasional Div 2/3 contests for ambiguous, un-templated reasoning: the skill of spotting the technique from an *unnamed* prompt.
- **Advent of Code** — fun, broad, less templated.
- **Debug your own systems** — the highest form of practice. Treat every RAG/LOB bug as a rep: hypothesis → isolate → verify.
- **Read great source code** — LlamaIndex internals, a small allocator, etc. Study how strong engineers decompose problems.
- **Struggle-first rule** — 20–30 min stuck *before* looking at a solution; the learning is in the struggle.

### Layer 3 — Systems fundamentals (OS & networks — by doing)

Pair one great resource with hands-on building; reading alone won't stick.

- **OS:** *Operating Systems: Three Easy Pieces* (OSTEP, free) + build one thing — a shell, a memory allocator, or a thread pool.
- **Networks:** **Stanford CS144** (you build a working TCP stack in C++) + *Beej's Guide to Network Programming*. This directly powers the LOB/Binance work.
- **Your shortcut:** the LOB + Binance feed *is* OS/networks practice (sockets, TCP, event loops, buffering, ordering). Understand *why* each piece works instead of treating it as plumbing.
- **Calibration:** for the AI-eng lane you need enough to reason in system design and defend the LOB — one solid pass through OSTEP + CS144 plus your projects, **not** kernel-hacker depth.

### Interview narration

- **AI/ML system design** out loud (design a RAG system, serve an LLM at scale); **classic system design** with the TC trace + LOB; **6–8 STAR stories**; mocks light in late August, hard in September.

---

## Part 5 — Weekly roadmap (6 July → first week of September)

<aside>
🧩

Every week is split into **🔨 By hand** (no AI on the core — this is where skill compounds) and **🤖 With AI / OpenCode** (leverage on plumbing — then read it and pass the explain-back test). Full-time internship assumed: this is your ~2h/day deep work + weekend fundamentals.

</aside>

- Week 1 (Jul 6–12) — Baseline RAG, end-to-end and ugly
    
    **AI flagship**
    
    - 🔨 **By hand:** the chunking design (choose verse/shloka boundaries + the metadata schema); the core retrieval function (embed query → similarity search → assemble context); the prompt template; wire the full question→answer loop yourself so you understand every hop.
    - 🤖 **With AI:** repo + dependency scaffolding; the raw scripture parser/loader glue; the minimal FastAPI endpoint boilerplate; a throwaway UI.
    
    **DSA / problem-solving**
    
    - 🔨 NeetCode 150 — Arrays & Hashing (daily, struggle-first). 🤖 nothing — never let AI solve DSA.
    
    **Fundamentals (weekend)**
    
    - 🔨 Sat: Karpathy *micrograd* — build an autograd engine by hand. Sun: review + plan.
    
    **Commute:** 3B1B attention (rewatch), Latent Space.
    
- Week 2 (Jul 13–19) — Eval harness (the differentiator)
    
    **AI flagship**
    
    - ⚠️ **Prereq (do first):** fix the one over-length chunk that 400-errors embeddings (BG18.66 Shankara ≈ 8.9k tokens > the 8191 cap — truncate now, split properly later), then run the pipeline so the Chroma index builds, and eyeball that `retrieve()` returns sensible verses. You can't evaluate retrieval that isn't running.
    - 🔨 **By hand — golden set:** a *frozen* `eval/golden.jsonl`, each row `{id, question, expected_verse_ids:[…], theme}` mapping a question → the verse id(s) that answer it (e.g. `BG2.47`). Write ~40 yourself first (karma yoga, three guṇas, sthitaprajña, bhakti, dhyāna); grow toward ~150.
    - 🔨 **By hand — metrics (do NOT delegate):** `recall@k` (expected verse in top-k) and `MRR` (1/rank of first hit). Relevance = `hit.meta['_id']` ∈ expected_verse_ids. **Dedupe to unique verse ids before ranking** — you store 5 commentator chunks per verse, so undeduped recall is inflated; making that call *is* the learning.
    - 🔨 **By hand — runner:** loop golden set → `retrieve()` → compute metrics → append a row to `eval/results.csv` tagged with a **config label** (embedding model, top_k, commentators, chunking variant). That CSV *is* keeping the table. Run it on your current retrieve() = **your baseline — record it.**
    - 🔨 **Prove the loop:** change ONE thing (top_k 5→10, drop transliteration from embedded text, dedupe-per-verse) and watch the metric move. First eval-table A/B = first CV bullet.
    - 🤖 **With AI:** LLM-bootstrap candidate Q&A from chunks (then **human-review every one**); wire **RAGAS** (faithfulness, answer relevancy, context precision/recall); load/save boilerplate; plotting.
    - 📚 **Read:** Hamel Husain evals ([hamel.dev/blog](http://hamel.dev/blog)), RAGAS docs ([docs.ragas.io](http://docs.ragas.io)), Jason Liu *Systematically Improving RAG* ([jxnl.co](http://jxnl.co)), Chip Huyen *AI Engineering* eval chapters.
    
    **LOB**
    
    - 🔨 **By hand:** re-read your own C++, pass the explain-back test, annotate the core data structure. 🤖 none (this is an understanding pass).
    
    **DSA:** Two Pointers + Sliding Window.
    
    **Fundamentals (Sat):** 🔨 OSTEP intro + start a tiny shell (fork/exec) OR Karpathy *makemore* (bigram).
    
- Week 3 (Jul 20–26) — Hybrid retrieval
    
    **AI flagship**
    
    - 🔨 **By hand:** implement BM25 (or wire a sparse index) and the **score-fusion logic** yourself; run the A/B vs baseline and record the delta in your table; reason about *why* it moved.
    - 🤖 **With AI:** glue to plug the sparse index into the pipeline; config toggles; any data reshaping.
    
    **DSA:** Stack + Binary Search. Weekend: one **Codeforces** Div 3 for un-templated reasoning.
    
    **Fundamentals (Sat):** 🔨 CS144 lab 0–1 (start building TCP) OR *makemore* (MLP).
    
- Week 4 (Jul 27–Aug 2) — Reranking + citations
    
    **AI flagship**
    
    - 🔨 **By hand:** integrate a cross-encoder reranker and reason about the top-k / latency trade-off; design the citation format (chapter:verse) + the **citation-accuracy metric**; measure.
    - 🤖 **With AI:** reranker API wiring; citation formatting/prompt scaffolds.
    
    **LOB**
    
    - 🔨 **By hand:** implement remaining order types (limit / market / cancel / modify, IOC/FOK) + the event-stream emission logic.
    - 🤖 **With AI:** test fixtures/scaffolding; repetitive boilerplate.
    
    **DSA:** Linked List + Trees (start).
    
    **Fundamentals (Sat):** 🔨 CS144 continue, or OSTEP memory → build a memory allocator.
    
- Week 5 (Aug 3–9) — Faithfulness + agentic retrieval
    
    **AI flagship**
    
    - 🔨 **By hand:** the **agent control loop** (when to retrieve, multi-hop for cross-references) — core, write it yourself; the faithfulness check ("not in my texts") + its metric; measure.
    - 🤖 **With AI:** tool/function-call boilerplate; retry/error-handling glue; prompt scaffolds.
    
    **DSA:** Trees (finish) + Heaps / Priority Queue.
    
    **Fundamentals (Sat):** 🔨 build a thread pool (OS + concurrency — feeds the LOB).
    
- Week 6 (Aug 10–16) — Observability + LOB goes live
    
    **AI flagship**
    
    - 🔨 **By hand:** decide *what* to trace and which metrics matter; instrument the pipeline spans yourself.
    - 🤖 **With AI:** Langfuse/Phoenix wiring; dashboard boilerplate.
    
    **LOB**
    
    - 🔨 **By hand:** the Binance L2/depth integration logic — parsing, ordered event stream, **snapshot + incremental recovery** (this is your networking learning — understand every step).
    - 🤖 **With AI:** WebSocket client boilerplate; JSON parsing scaffolds; reconnect glue.
    
    **DSA:** Backtracking + Graphs (start).
    
    **Fundamentals:** this week's LOB networking *is* the fundamentals — go deep on why (TCP, ordering, backpressure).
    
- Week 7 (Aug 17–23) — Performance: latency + throughput
    
    **AI flagship**
    
    - 🔨 **By hand:** measure p50/p99 per stage; reason about + implement the optimisations (async, batching, semantic caching) and **prove** the gains.
    - 🤖 **With AI:** load-test harness scaffolding; caching boilerplate; benchmark plotting.
    - 🖥️ **Optional stretch — local LLM serving (the *other* axis from Week 8's deploy):** stand up an open model via **vLLM / Ollama / TGI** and measure serving p50/p99, throughput, batching, quantization. This is the inference-optimization *learning* track — interview-valuable, but NOT required to deploy (the demo stays on a hosted API). Read: vLLM ([docs.vllm.ai](http://docs.vllm.ai)), Ollama ([ollama.com](http://ollama.com)), Chip Huyen *AI Engineering* inference chapter.
    
    **LOB**
    
    - 🔨 **By hand:** deterministic replay + invariants; the benchmarking methodology (p50/p99, throughput).
    - 🤖 **With AI:** benchmark harness/plots; test-data generation.
    
    **DSA:** Graphs (finish) + 1-D DP (start).
    
    **Fundamentals (Sat):** 🔨 CS144 finish TCP / profiling practice.
    
- Week 8 (Aug 24–30) — Ship + write up (CV close-out)
    
    **AI flagship**
    
    - 🔨 **By hand:** the README/blog narrative + architecture diagram + the eval-table story; the deploy *decisions* (below).
    - 🚢 **Deploy = hosted API, NOT a local LLM.** Two independent axes: *where the app runs* (laptop → cloud) vs *who runs the LLM* (hosted API vs your own GPU). For a demo, **deploy to cloud + keep the hosted OpenAI/Gemini API** — simplest, cheapest, best quality. Self-hosting a model needs a cloud GPU ($$$) and is the separate Week-7 exercise.
    - 🚢 **Clean shape for this project:** the corpus is *static* (~3,576 chunks, embedded once) → **bundle the pre-built Chroma index into the Docker image** as a read-only artifact (no DB service). FastAPI app + bundled index + hosted key as a secret → push to **Hugging Face Spaces / Google Cloud Run / Render**.
    - ⚠️ **Two gotchas:** (1) query with the **same embedding model** you indexed with or vectors won't align (switching embeddings = re-embed everything); (2) a public deploy re-serves verbatim text → **license-gate it** (Prabhupada is copyrighted — keep it private via your `license`/`commentator` metadata).
    - 🤖 **With AI:** Dockerfile, host config, CI; a prose *draft* you then edit into your own voice.
    - 📚 **Read:** FastAPI deployment ([fastapi.tiangolo.com/deployment](http://fastapi.tiangolo.com/deployment)), Docker ([docs.docker.com/get-started](http://docs.docker.com/get-started)), HF Spaces ([huggingface.co/docs/hub/spaces](http://huggingface.co/docs/hub/spaces)), Cloud Run ([cloud.google.com/run/docs](http://cloud.google.com/run/docs)), Twelve-Factor ([12factor.net](http://12factor.net)).
    
    **LOB**
    
    - 🔨 **By hand:** architecture diagram + write-up. 🤖 **With AI:** deploy/demo config; README scaffolding.
    
    **DSA:** 1-D DP (finish) + Intervals.
    
    **Outcome:** ✅ **CV projects DONE** — both deployed + written up. Update the CV with metrics.
    
- Week 9 (Aug 31 → first week of Sept) — Flip to interview mode
    - 🔨 **By hand:** finalise the CV; polish both project write-ups + a one-page "what I built and understand" doc; first timed DSA mocks; write out the hardest deep-dive Q&A for RAG + LOB.
    - 🤖 **With AI:** generate mock interview questions + OA-style problems to drill against; format the CV/one-pager.

<aside>
🎟️

**September = pure interview prep.** No new project features — the building is done. Full plan in Part 6; question banks in Part 7.

</aside>

---

## Daily operating system — 4 hrs/day (2h focus + 2h commute)

<aside>
⏱️

**The rule that makes you cracked: consistency > intensity.** Four focused hours every day for two months compounds harder than any weekend binge. Never a zero day — a bad day is still 20 minutes of DSA.

</aside>

### The 2 deep-work hours (hands on keyboard, no AI for the core)

**Mon–Fri**

- **0:00–0:35 — DSA (daily, non-negotiable).** One medium by hand, no AI. Log every miss to Anki and re-solve it 3 days later. Follow the NeetCode 150 order.
- **0:35–2:00 — This week's build (from Part 5).** The by-hand *brains* only — eval harness, hybrid retrieval, agent logic, LOB core. Delegate plumbing *outside* this block.

**Saturday — "from scratch" fundamentals (this is the moat).**

- Build one primitive by hand: Karpathy's *micrograd → makemore → GPT*, or an OS/networks build (shell, allocator, thread pool, CS144 TCP). Being able to re-derive the internals is what separates you from prompt-jockeys.

**Sunday — review + consolidate.**

- Explain-back test on the week's AI-written code; update the eval table; redo the week's DSA misses cold; one timed problem; any reading/Anki you couldn't do on the bike; plan next week.

### The 2 commute hours (you cycle — so 100% audio, eyes on the road)

<aside>
🚲

Cycling needs situational awareness: one earbud (or bone-conduction), low volume, follow the law. Pick content you can *half-absorb safely* — save anything that needs real focus or code (Karpathy builds, dense math) for the desk.

</aside>

- **Cycling audio (conversational, robust to partial attention):** Latent Space, Dwarkesh Patel, Machine Learning Street Talk, TWIML, Lenny's / a16z AI episodes, Anthropic's podcast, and Jane Street's *Signals and Threads* (systems). Audiobooks of *AI Engineering* / *DDIA* on calmer routes.
- **Moved to the desk instead:** Anki spaced repetition + any reading (*Fluent Python*, cookbooks) — impossible on a bike, so fold them into the Sunday review or a 15-min wind-down.
- **Rule:** the commute is *input only* — never mistake a podcast for having done the work.

### How it maps to the two months

- **Month 1:** commute = fundamentals (transformers, Python internals, RAG basics); deep work = build the RAG through eval → hybrid → rerank; DSA = core patterns.
- **Month 2:** commute = systems + AI system design + eval depth; deep work = observability → perf → deploy, plus the LOB on Binance; DSA = harder sets + first mocks.

<aside>
🔥

**What actually separates the cracked from the merely busy:** (1) you can re-derive your primitives from scratch; (2) everything you build is measured; (3) you attack your *weakest* skill daily (DSA), not your favourite; (4) you read primary sources — papers, cookbooks, the best blogs — not clone-along tutorials.

</aside>

---

## Part 6 — September: the interview-prep month

Projects are shipped; September is purely about converting them into offers. Suggested weekly rhythm:

**Daily / weekly cadence**

- **Timed DSA, daily** — 2–3 problems under a clock, mixed patterns, company-tagged for your targets. Review every miss until you can re-derive it cold.
- **Mock interviews, 2–3×/week** — coding *and* system design, out loud, with a human (peers or [interviewing.io](http://interviewing.io) / Pramp). Highest-ROI activity of the month.
- **AI/ML system design, 2×/week** — drill the 5-step framework (problem framing → architecture → deep dive → trade-offs → conclusion) on RAG, recommendation, and LLM-serving prompts. Your scripture-RAG flagship is your best case study.
- **Classic system design, 1×/week** — reuse the Tenant Catalog end-to-end trace + the LOB.
- **C++ / low-latency review** — drill the LOB-adjacent questions (memory model, RAII, smart pointers, `std::` container complexity, threading/locks, cache/false sharing) so you can defend the project cold.
- **Project deep-dive prep** — write out the hardest questions an interviewer could ask about the RAG and LOB, then answer them in writing.
- **Behavioural / STAR stories** — 6–8 polished stories: "why quant / why this firm", a conflict, a failure, your proudest build.
- **Online-assessment (OA) practice** — timed HackerRank-style rounds, since many firms screen with an OA first.

**Logistics**

- **Applications + tracking** — target list (Millennium AI eng, BAM, Marshall Wace + Imperial 6-month placements), deadlines, referrals, a simple tracker.
- Warm up before each real interview with one easy problem; protect sleep on interview days.

---

## Part 7 — Question banks & practice resources

**Coding / DSA (hard problems)**

- [**LeetCode**](https://leetcode.com) — the standard. Grind Hard + company-tagged lists for your target firms.
- **NeetCode 150 / NeetCode Pro** — your pattern spine (already the July–Aug base).
- [**Codeforces**](https://codeforces.com) — the hardest raw problem-solving; Div 2/3 problems push you beyond LeetCode. See the community lists "Must-Solve Hard LeetCode Problems for Online Assessments" and the CF-rating ↔ LeetCode-hard mapping.
- [**HackerRank**](https://www.hackerrank.com) — practice timed OAs (many firms' first screen).
- [**AtCoder**](https://atcoder.jp) — clean algorithmic problems; Beginner Contests are excellent.

**Quant-dev question banks**

- [**QuantQuestions.io**](http://QuantQuestions.io) — quant interview question bank (Jane Street, Citadel, Two Sigma).
- [**OpenQuant**](https://openquant.co/questions) — ~185 questions with video solutions.
- [**CoachQuant**](https://coachquant.co) — free & open-source bank of real quant interview questions.
- **efinancialcareers / Quantt / [techinterview.org](http://techinterview.org)** — curated real HFT C++ & low-latency questions.
- *Optional (brainteaser-heavy):* [**Brainstellar**](https://brainstellar.com), [**TraderMath**](https://tradermath.org) — skip the pure-probability puzzles given your focus, but useful if a firm's OA includes mental math.

**C++ / low-latency (LOB defense)**

- efinancialcareers *"hardest C++ HFT questions"* + r/cpp quant-dev threads — memory pool, thread pool, lock-free, template metaprogramming.
- Drill list: memory model, RAII, move semantics, smart pointers, `std::` container complexity, false sharing / cache lines, mutex vs lock-free.

**AI / ML system design (your lane)**

- [**Hello Interview — "ML System Design in a Hurry"**](https://www.hellointerview.com/learn/ml-system-design/in-a-hurry/introduction) — best-regarded framework + practice questions.
- [**alexeygrigorev/ai-engineering-field-guide**](https://github.com/alexeygrigorev/ai-engineering-field-guide) — AI system design interview + RAG patterns (framing → architecture → deep dive → trade-offs).
- [**alirezadir/Machine-Learning-Interviews**](https://github.com/alirezadir/Machine-Learning-Interviews) — ML system design formula + sample questions.
- [**System Design Handbook — LLM System Design**](https://www.systemdesignhandbook.com/guides/llm-system-design/) + IGotAnOffer / Exponent ML system-design guides.
- **Chip Huyen — *Introduction to Machine Learning Interviews*** (free book).

**Mocks**

- [**interviewing.io**](http://interviewing.io) and [**Pramp**](https://www.pramp.com) — free/peer mock interviews (coding + system design).

---

## Part 8 — Resources: YouTube (watch for models, not copy-alongs)

<aside>
📺

Rule: watch for **mental models and to unblock active work** — never count a build-along as having built the thing.

</aside>

**Watch (high signal)**

- **AI/LLM fundamentals:** *Andrej Karpathy* — *Neural Networks: Zero to Hero*, *Let's build GPT*, *Intro to LLMs* / *Deep Dive into LLMs* (code along by hand). *3Blue1Brown* — neural nets + transformers/attention (best intuition anywhere).
- **DSA:** *NeetCode* (watch *after* attempting; focus on the pattern). *Abdul Bari* for algorithm theory when stuck.
- **System design:** *ByteByteGo* (Alex Xu) for interview rounds; *Hussein Nasser* for backend/networking depth.
- **C++ / low-latency (LOB):** CppCon — *"When a Microsecond Is an Eternity"* (Carl Cook), once; *The Cherno* as a reference.
- **Python craft:** *ArjanCodes* + *mCoding* for clean, well-structured Python.

**Skip**

- "Build a full RAG app in 3 hours" clone-alongs (build retrieval/eval by hand from docs instead).
- "Top 10 skills to get hired" motivational content.
- Long LangChain/LlamaIndex full-course tutorials — read the docs, it's faster.

---

## Part 9 — Spending your £500 Bonusly + Claude Code

<aside>
🎓

**Courses / tutorials — buy vs skip.** Default: don't buy video bundles; build the project and read the free current-practice material.

- **Skip:** generic Udemy / Coursera "AI Engineer Bootcamp" video bundles — copy-along slop; you'll learn more shipping the RAG.
- **Free & current (use these):** [DeepLearning.AI](http://DeepLearning.AI) short courses (RAG, agents, evals — built with LangChain / LlamaIndex / Anthropic); Hamel Husain's blog *LLM Evals: Everything You Need to Know* ([hamel.dev](http://hamel.dev)); LangChain & LlamaIndex engineering blogs + docs; Anthropic & OpenAI cookbooks; Chip Huyen's blog; NVIDIA DLI *Evaluating RAG and Semantic Search Systems*.
- **Worth Bonusly (cheap, interview-ROI):** NeetCode Pro (DSA) · ByteByteGo (system design — now includes ML / GenAI system design) · Hello Interview Premium (ML system design + mock interviews).
- **Gold standard but overkill for £500:** Maven's *AI Evals for Engineers & PMs* (Husain & Shankar) — the best eval course anywhere, but a ~$2k live cohort. Get the free blog + talks instead.
</aside>

| Item | Why | Approx £ |
| --- | --- | --- |
| **Claude Code / Claude Max (or Pro)** | Your OpenCode leverage engine; Max if you code daily | Pro ~£15/mo · Max ~£90/mo |
| **AI Engineering** (Chip Huyen) | Maps ~1:1 onto your flagship: eval, retrieval, inference optimisation, observability | ~£45 |
| **Designing Machine Learning Systems** (Chip Huyen) | The ML-systems companion — production ML thinking | ~£40 |
| **Designing Data-Intensive Applications** (Kleppmann) | Maps to Tenant Catalog: Dynamo, schemas, distributed data | ~£40 |
| **Fluent Python** (Ramalho) | Deep Python — matches how Platform writes code | ~£45 |
| **Cracking the Coding Interview** (or NeetCode Pro) | DSA interview prep — your weak spot | ~£30 |
| **API / compute credits** (Anthropic/OpenAI + vector DB free tier) | Powers the RAG flagship | ~£30–50 |

<aside>
💡

Free but high-value: [fast.ai](http://fast.ai), the Hugging Face NLP course, NeetCode's free roadmap, CS50/MIT OCW. Spend Bonusly on durable books + your Claude subscription.

</aside>

<aside>
⚖️

**Compressed to one sentence:** finish the RAG flagship + LOB (deployed and written up) by the start of September so your CV is done bar FundApps; build the brains by hand and delegate the plumbing to maximise real code; and grind DSA + system design so September can be nothing but interviews.

</aside>

---

## Part 10 — The metrics scoreboard (measurable CV leverage)

<aside>
📊

**The one rule:** every project bullet must be a **measured delta** — *"improved X from A → B, measured by method M."* A number you optimised beats a feature you built. Before you change anything, **record the baseline** — a metric with no baseline is worthless, and "after" numbers with no "before" read as noise. Keep a running **metrics log** per project (a table of: metric · baseline · after · how measured · what I changed).

</aside>

<aside>
🎯

**What "cracked" actually means in numbers:** you can (1) show a before→after delta on every optimisation, (2) name the method that produced the number (RAGAS / CloudWatch / a load test / a profiler), and (3) explain *why* it moved. Engineers who can't produce a baseline get exposed in the deep-dive.

</aside>

### Project 1 — RAG flagship (your headline metrics)

| Metric to optimise | How to measure | The CV bullet it unlocks |
| --- | --- | --- |
| **Retrieval quality** — recall@k, MRR, nDCG | Frozen 150-Q golden set + RAGAS; log per experiment | "recall@5 0.61 → 0.88 after hybrid + rerank" |
| **Faithfulness / hallucination rate** | RAGAS faithfulness + manual grade on golden set | "cut ungrounded answers 22% → 3%" |
| **Citation accuracy** (chapter:verse correct) | Your own citation-accuracy metric vs golden refs | "94% verifiable citations" |
| **Latency p50/p99 per stage** | Timers per stage + Langfuse/Phoenix traces | "p99 3.2s → 900ms via async + semantic cache" |
| **Throughput / QPS** | Load test (Locust / k6) at fixed latency SLO | "sustained N QPS under 1s p95" |
| **Cost per query** | Token + API $ per query, tracked in traces | "−40% $/query via rerank-k tuning + caching" |
| **Cache hit rate** | Semantic-cache instrumentation | "37% cache hit rate cut latency + cost" |

### Project 2 — FundApps Platform / Tenant Catalog (backend & distributed-systems signal)

| Metric to collect | How to measure | The CV bullet it unlocks |
| --- | --- | --- |
| **DynamoDB read/write p50/p99** | CloudWatch table + API metrics | "sub-Xms p99 blueprint lookups on a single-table model" |
| **Cost / capacity vs the rejected design** | RCU-WCU or monthly $ vs S3-per-version option | "−X% projected storage cost vs S3-pointer approach" |
| **Correctness — validations enforced / bad configs blocked** | Count rules + invalid schemas caught pre-write (SSE) | "server-side validation blocked N malformed schemas pre-write" |
| **Scale modeled** — blueprints / versions / tenants | Table item counts; largest item size vs 400KB limit | "versioned config across N tenants within the 400KB item bound" |
| **Test coverage on your modules** | `pytest --cov` | "X% coverage across N endpoints" |
| **Async endpoint latency / throughput** | Time the SSE + query endpoints under load | "async SSE validation streaming to the UI" |

<aside>
🔎

Ask Anibe *"where do I find CloudWatch metrics + cost for the catalog table?"* — a legit question that also signals you care about production behaviour. You don't need to shadow another team to mine these numbers.

</aside>

### Project 3 — LOB matching engine (systems / quant-adjacent signal)

| Metric to optimise | How to measure | The CV bullet it unlocks |
| --- | --- | --- |
| **Throughput — orders/sec** | Benchmark harness replaying a fixed order stream | "matched X orders/sec on a single core" |
| **Per-order latency p50/p99/p99.9** | High-res timers around the match path; histogram | "Yµs p99 order-to-fill latency" |
| **Allocation / GC pressure** | C++ heap profiler / C# allocation profiler | "−X% allocations via object pooling → tighter tail latency" |
| **Correctness — invariants + replay determinism** | Assert never-crossed-book + qty-conserved over replay | "deterministic replay with N invariants enforced" |
| **Binance feed recovery time** | Time from disconnect → resynced book (snapshot + incr.) | "reconnects + resyncs L2 book in under Xs" |

<aside>
🧪

**Cracked-dev habits that *produce* these numbers** (do these and the metrics fall out for free):

- **Benchmark before you optimise.** Never change perf code without a before number — that IS the leverage.
- **Profile, don't guess.** Flamegraph the hot path; your bullet becomes "profiled X, found bottleneck Y, fixed it, measured the gain."
- **Test coverage as a number.** `pytest --cov` on every project; "X% coverage" is a credibility signal.
- **A/B every change.** One variable at a time against a frozen baseline — the eval-table discipline from Part 1 applies to *all three* projects.
- **Keep the artifact.** Screenshot the graph / eval table / flamegraph and drop it in each README. Interviewers trust a chart over a claim.
</aside>

<aside>
📝

**Collection protocol — do this weekly, not in September:** at the end of each build week, append to that project's metrics log: *what I changed · baseline · after · how I measured it · one sentence on why it moved.* By Week 8 your CV bullets write themselves and you'll have a deep-dive answer for every number.

</aside>