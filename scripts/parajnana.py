"""
parajnana — a terminal chat companion for the Bhagavad Gita RAG (परज्ञान, "supreme knowledge").

    python scripts/parajnana.py

A real multi-turn conversation, not one-shot Q&A: each answer streams in as
it's generated, and follow-ups ("what about that verse?") retrieve using
recent conversation context, not just the latest message in isolation.

Commands (typed instead of a question):
    /help             show this list
    /sources          toggle the retrieved-passages panel (on by default)
    /topk <n>         change how many passages are retrieved per turn
    /diverse <n> [m]  max passages per verse (0 = off), optional candidate pool x m
    /novelty          toggle holding back verses already cited this session
    /clear            forget the conversation so far and start fresh
    /exit, /quit      leave (Ctrl+C / Ctrl+D also work)

Both output streams are re-opened as UTF-8 before rich's Console is constructed. Windows
defaults stdout to cp1252, which cannot encode the Devanagari banner or the "·"
separators, and without the reconfigure the REPL dies with UnicodeEncodeError on its very
first print.
"""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

import embeddings as rag  # noqa: E402
import retrieval  # noqa: E402
from rich.console import Console  # noqa: E402
from rich.live import Live  # noqa: E402
from rich.markdown import Markdown  # noqa: E402
from rich.panel import Panel  # noqa: E402
from rich.table import Table  # noqa: E402

console = Console()

BANNER = r"""
[bold yellow] परज्ञान  ·  parajnana[/]
[dim]a conversation with the Bhagavad Gita[/]
"""

EMPTY_CELL = "—"

RETRIEVAL_METHOD = "hybrid"
"""Dense + BM25 fused with RRF, passed explicitly to the dispatcher on every call.

Passing it explicitly is the point: a stray RETRIEVAL_METHOD in the environment would
otherwise quietly downgrade the chat to dense, or select "graph", which is still stubs in
src/graph_retrieval.py.
"""

DEFAULT_MAX_PER_VERSE = 0
"""Passages allowed per verse before the rest are demoted; 0 turns the cap off.

Chunking is one document per (verse, commentator), so a top_k of 5 can come back as five
commentaries on a single verse — repetitive context for the generator. Five slots filled
by five DIFFERENT verses read like an answer; five commentaries on one verse read like a
stuck record. The cap is presentation, not ranking — nothing is ever re-scored, see
select_passages() — and it is tunable per session with /diverse.
"""

DEFAULT_POOL_MULTIPLIER = 6
"""Over-fetch factor: the retriever is asked for top_k x this before thinning.

Thinning can only discard, so the candidate pool has to be larger than top_k or capping
per verse would simply return fewer passages than the user asked for.
"""


def load_collection():
    with console.status("[dim]loading index...[/]", spinner="dots"):
        documents = rag.load_documents()
        collection = rag.get_chroma_collection()
        rag.index_documents(collection, documents)
    return collection


def select_passages(
    hits: list[dict],
    top_k: int,
    max_per_verse: int,
    cited_verses: set[str] | None = None,
    prefer_unseen: bool = True,
) -> list[dict]:
    """Choose which retrieved chunks the generator and the sources table actually see.

    Nothing is ever re-scored: chunks are sorted into tiers and taken in the
    retriever's own rank order within each tier.

        unseen        a verse not yet cited this session, still under the per-verse cap
        already_cited a verse already cited in an earlier turn
        over_cap      a chunk over the per-verse cap

    Unseen first is what stops two verses answering every question in a session.
    The other two tiers are padding, not exclusions — a narrow query ("Shankara on
    18.66") legitimately has one verse, and starving it would be worse than
    repeating. They are only reached when the unseen tier cannot fill top_k.

    prefer_unseen=False collapses already_cited into unseen, for turns that are ABOUT a
    verse already discussed — there, repeating it is the correct answer.
    """
    cited_verses = cited_verses or set()
    unseen: list[dict] = []
    already_cited: list[dict] = []
    over_cap: list[dict] = []
    counts: dict[str, int] = {}

    for hit in hits:
        verse_id = str(hit["meta"].get("_id", "?"))
        taken_for_verse = counts.get(verse_id, 0)
        counts[verse_id] = taken_for_verse + 1
        if max_per_verse > 0 and taken_for_verse >= max_per_verse:
            over_cap.append(hit)
        elif prefer_unseen and verse_id in cited_verses:
            already_cited.append(hit)
        else:
            unseen.append(hit)

    return (unseen + already_cited + over_cap)[:top_k]


def render_sources(hits: list[dict]) -> Table:
    """Sources table for both hit shapes: fused hybrid hits and plain dense hits.

    Hybrid hits carry an "rrf_score" and a "distance" that is NaN when only BM25
    surfaced the chunk — printing that NaN as a number was hiding the far more
    useful fact of *which leg* found the passage. The leg now comes from the hit's
    own "found_by" field; inferring it from a non-NaN distance labelled every
    both-legs hit as "dense", which understated how often BM25 was agreeing.
    """
    fused = any("rrf_score" in hit for hit in hits)

    table = Table(title="retrieved passages", show_header=True, header_style="bold cyan", expand=True)
    table.add_column("verse", style="cyan", no_wrap=True)
    table.add_column("commentator", style="magenta", no_wrap=True)
    table.add_column("found by", style="green", no_wrap=True)
    table.add_column("dist", justify="right", style="dim")
    if fused:
        table.add_column("rrf", justify="right", style="dim")

    for hit in hits:
        meta = hit["meta"]
        distance = hit.get("distance")
        has_distance = isinstance(distance, (int, float)) and not math.isnan(distance)
        row = [
            str(meta.get("_id", "?")),
            str(meta.get("commentator", "?")),
            hit.get("found_by", "dense" if has_distance else "bm25"),
            f"{distance:.3f}" if has_distance else EMPTY_CELL,
        ]
        if fused:
            rrf_score = hit.get("rrf_score")
            row.append(f"{rrf_score:.4f}" if rrf_score is not None else EMPTY_CELL)
        table.add_row(*row)
    return table


def print_help(max_per_verse: int, pool_multiplier: int, novelty: bool) -> None:
    console.print(
        Panel(
            "[bold]/help[/]             show this list\n"
            "[bold]/sources[/]          toggle the retrieved-passages panel\n"
            "[bold]/topk <n>[/]         change how many passages are retrieved per turn\n"
            "[bold]/diverse <n> \\[m][/]  max passages per verse, 0 = off; pool = topk x m "
            f"[dim](now: {max_per_verse}, x{pool_multiplier})[/]\n"
            f"[bold]/novelty[/]          hold back verses already cited [dim](now: {'on' if novelty else 'off'})[/]\n"
            "[bold]/clear[/]            forget the conversation so far\n"
            "[bold]/exit[/]             leave the conversation",
            title="commands",
            border_style="dim",
        )
    )


def is_about_an_earlier_verse(question: str) -> bool:
    """True when the turn revisits ground already covered ("what about that one?", "explain 18.66").

    Such a turn has to be allowed to return the same verse again, so novelty is suppressed
    for it — holding back already-cited verses only makes sense on new ground.
    """
    return retrieval.is_reference_back(question) or "verse" in retrieval.parse_query_filters(question)


def retrieve_candidates(collection, history: list[dict], question: str, pool_size: int) -> list[dict]:
    """Retrieve the candidate pool for one chat turn.

    Two different texts go in, on purpose. What gets EMBEDDED is the condensed query,
    which carries the last CHAT_HISTORY_TURNS exchanges only when this turn actually
    refers back — a self-contained question is embedded alone so the previous topic cannot
    drag retrieval back to its verses. The raw question is passed separately because hard
    metadata filters must come from THIS turn only.
    """
    return retrieval.retrieve(
        collection,
        retrieval.conversational_query(history, question),
        pool_size,
        method=RETRIEVAL_METHOD,
        question=question,
        context=retrieval.filter_context(history),
    )


def main() -> None:
    """Run the read-eval-print loop until the user leaves.

    cited_verses is every verse the session has already put in front of the user.
    Retrieval is stateless and will happily return the same top verse for four related
    questions in a row; that set is the only memory that stops it.
    """
    console.print(BANNER)
    collection = load_collection()

    console.print(
        f"[dim]embeddings: {rag.EMBEDDING_MODEL} ({rag.EMBEDDING_PROVIDER}) · "
        f"generation: {rag.CHAT_MODEL} ({rag.CHAT_PROVIDER}) · retrieval: {RETRIEVAL_METHOD} · "
        f"{collection.count()} chunks indexed[/]\n"
        "[dim]type /help for commands, /exit to leave[/]\n"
    )

    try:
        rag.require_generation_key()
    except Exception as exc:
        console.print(f"[red]warning:[/] generation unavailable ({exc}) — set up your provider in .env")

    history: list[dict] = []
    cited_verses: set[str] = set()
    show_sources = True
    novelty = True
    top_k = rag.RETRIEVAL_TOP_K
    max_per_verse = DEFAULT_MAX_PER_VERSE
    pool_multiplier = DEFAULT_POOL_MULTIPLIER

    while True:
        try:
            question = console.input("[bold cyan]you[/] > ").strip()
        except (EOFError, KeyboardInterrupt):
            console.print("\n[dim]farewell.[/]")
            break

        if not question:
            continue

        if question in ("/exit", "/quit"):
            console.print("[dim]farewell.[/]")
            break
        if question == "/help":
            print_help(max_per_verse, pool_multiplier, novelty)
            continue
        if question == "/clear":
            history.clear()
            cited_verses.clear()
            console.print("[dim]conversation cleared.[/]\n")
            continue
        if question == "/novelty":
            novelty = not novelty
            console.print(
                f"[dim]novelty {'on — verses already cited this session are held back' if novelty else 'off'}.[/]\n"
            )
            continue
        if question == "/sources":
            show_sources = not show_sources
            console.print(f"[dim]sources panel {'on' if show_sources else 'off'}.[/]\n")
            continue
        if question.startswith("/topk"):
            parts = question.split()
            if len(parts) == 2 and parts[1].isdigit():
                top_k = int(parts[1])
                console.print(f"[dim]top_k set to {top_k}.[/]\n")
            else:
                console.print("[dim]usage: /topk <n>[/]\n")
            continue
        if question.startswith("/diverse"):
            parts = question.split()
            if len(parts) == 1:
                console.print(
                    f"[dim]max {max_per_verse} passage(s) per verse, candidate pool = top_k x {pool_multiplier}[/]\n"
                )
            elif len(parts) in (2, 3) and all(part.isdigit() for part in parts[1:]):
                max_per_verse = int(parts[1])
                if len(parts) == 3:
                    pool_multiplier = max(int(parts[2]), 1)
                console.print(
                    f"[dim]max {max_per_verse} passage(s) per verse"
                    f"{' (cap off)' if max_per_verse == 0 else ''}, pool = top_k x {pool_multiplier}.[/]\n"
                )
            else:
                console.print("[dim]usage: /diverse <max-per-verse> \\[pool-multiplier][/]\n")
            continue
        if question.startswith("/"):
            console.print(f"[dim]unknown command: {question} (try /help)[/]\n")
            continue

        thins_the_pool = max_per_verse > 0 or novelty
        pool_size = top_k * pool_multiplier if thins_the_pool else top_k
        revisiting = is_about_an_earlier_verse(question)
        candidates = retrieve_candidates(collection, history, question, pool_size)
        hits = select_passages(
            candidates, top_k, max_per_verse, cited_verses, prefer_unseen=novelty and not revisiting
        )

        answer = ""
        console.print()
        try:
            with Live(console=console, refresh_per_second=12, vertical_overflow="visible") as live:
                for token in rag.generate_chat_answer_stream(history, question, hits):
                    answer += token
                    live.update(Panel(Markdown(answer), title="parajnana", border_style="yellow"))
        except Exception as exc:
            console.print(f"[red]generation failed ({type(exc).__name__}): {exc}[/]")
            console.print("[dim]showing retrieved passages only.[/]")
            answer = ""

        if show_sources and hits:
            console.print(render_sources(hits))
        console.print()

        cited_verses.update(str(hit["meta"].get("_id", "?")) for hit in hits)

        history.append({"role": "user", "content": question})
        if answer:
            history.append({"role": "assistant", "content": answer})


if __name__ == "__main__":
    main()
