"""Hybrid retrieval: dense (bge/Chroma) + sparse (BM25) fused with RRF, under filters.

Three regexes recognise a verse reference, in decreasing specificity:
VERSE_REF_RE matches "BG2.47", "2.47" and "2:47" — the optional BG prefix matters because
ids look like "BG2.47" and \\b never fires between the "G" and the "2". CHAPTER_VERSE_RE
matches "chapter 4 verse 7" and "ch. 4, v. 7". CHAPTER_ONLY_RE matches a bare "chapter 14",
which is a looser but still usable constraint.
"""

from __future__ import annotations

import os
import re
import unicodedata

import numpy as np
from rank_bm25 import BM25Okapi

import embeddings as rag

VERSE_REF_RE = re.compile(r"\b(?:bg\s*)?(\d{1,2})\s*[.:]\s*(\d{1,3})\b")
CHAPTER_VERSE_RE = re.compile(r"\bch(?:apter|\.)?\s*(\d{1,2})\b\D{0,12}?\bv(?:erse|\.)?\s*(\d{1,3})\b")
CHAPTER_ONLY_RE = re.compile(r"\bchapter\s*(\d{1,2})\b")

COMMENTATOR_ALIASES = {
    "sankar": "sankar",
    "shankar": "sankar",
    "shankara": "sankar",
    "shankaracharya": "sankar",
    "adi shankara": "sankar",
    "raman": "raman",
    "ramanuja": "raman",
    "abhinav": "abhinav",
    "abhinava": "abhinav",
    "abhinavagupta": "abhinav",
    "abhinava gupta": "abhinav",
    "prabhu": "prabhu",
    "prabhupada": "prabhu",
    "bhaktivedanta": "prabhu",
    "siva": "siva",
    "sivananda": "siva",
    "swami sivananda": "siva",
}
_ALIAS_PATTERNS = [
    (re.compile(rf"\b{re.escape(alias)}\w*"), len(alias), canonical)
    for alias, canonical in COMMENTATOR_ALIASES.items()
]

_bm25_index: BM25Okapi | None = None
_bm25_documents: list[rag.Document] | None = None
_bm25_signature: tuple | None = None

TOKENIZER_VERSION = "fold-v1"


def fold_diacritics(text: str) -> str:
    """Strip diacritics from LATIN text so ASCII queries match the IAST corpus.

    The corpus is transliterated Sanskrit with diacritics; users type ASCII. BM25 scores
    'sthitaprajña' and 'sthitaprajna' as unrelated tokens, so every Sanskrit term typed
    plainly missed. Measured: all 3576 chunks contain diacritics, and BG2.54 tokenises to
    'sthitaprajñasya' — 'sthitaprajna' was never a lexical match.

    Devanagari is deliberately left intact. Its virama and nukta are ALSO combining
    marks, and dropping them changes the word outright. After NFKD a Latin base letter
    is always plain ASCII, so requiring an ASCII base restricts folding to Latin script.
    """
    folded = []
    latin_base = False
    for char in unicodedata.normalize("NFKD", text):
        if unicodedata.combining(char):
            is_structural_mark = not latin_base
            if is_structural_mark:
                folded.append(char)
            continue
        latin_base = char.isascii() and char.isalpha()
        folded.append(char)
    return "".join(folded)


def tokenize(text: str) -> list[str]:
    """Lowercased, diacritic-folded alphanumeric tokens for BM25.

    Used for BOTH the corpus and the query, which is what keeps normalisation
    symmetric — folding only one side would be worse than folding neither.
    """
    return re.findall(r"\w+", fold_diacritics(text).lower())


def documents_from_collection(collection) -> list[rag.Document]:
    """Read back the exact chunks stored in the Chroma (bge) index as Documents.

    Building BM25 from the collection — not from data/raw — guarantees the sparse
    and dense sides rank the *same* chunk ids with the *same* metadata, which is
    what score fusion assumes.
    """
    stored = collection.get(include=["documents", "metadatas"])
    return [
        rag.Document(text=text or "", doc_id=doc_id, metadata=metadata or {})
        for doc_id, text, metadata in zip(stored["ids"], stored["documents"], stored["metadatas"])
    ]


def get_bm25_index(collection=None) -> tuple[BM25Okapi, list[rag.Document]]:
    """Build (or return cached) the BM25 index over the indexed chunks.

    Pass the Chroma collection to mirror the dense index; without one it falls
    back to loading data/raw. The cache is keyed on the source + chunk count, so
    re-indexing the collection rebuilds instead of serving a stale index.

    TOKENIZER_VERSION is part of that key because changing tokenize() changes every
    posting list without changing the document count, so a count-only key would happily
    serve a stale index. Bump TOKENIZER_VERSION whenever tokenize() or fold_diacritics()
    changes; it matters more once the index is cached to disk (see docs/ROADMAP.md).
    """
    global _bm25_index, _bm25_documents, _bm25_signature

    if collection is not None:
        signature = ("chroma", collection.name, collection.count(), TOKENIZER_VERSION)
    else:
        signature = ("raw", str(rag.RAW_DATA_DIR), None, TOKENIZER_VERSION)

    if _bm25_index is None or _bm25_documents is None or _bm25_signature != signature:
        documents = documents_from_collection(collection) if collection is not None else rag.load_documents()
        if not documents:
            raise RuntimeError(
                "No documents to build BM25 over — index the corpus first (python src/embeddings.py)."
            )
        _bm25_documents = documents
        _bm25_index = BM25Okapi([tokenize(document.text) for document in documents])
        _bm25_signature = signature

    return _bm25_index, _bm25_documents


def last_verse_ref(text: str) -> tuple[int, int] | None:
    """The LAST (chapter, verse) reference in the text, or None.

    Last, not first: when this runs over a condensed multi-turn query the earliest
    match is the OLDEST mention. "...surrender in 2.47? ... Did Shankara comment on
    18.66?" must resolve to 18.66. Both patterns compete on position, so whichever
    phrasing appears later in the text wins.
    """
    matches = [*CHAPTER_VERSE_RE.finditer(text), *VERSE_REF_RE.finditer(text)]
    if not matches:
        return None
    match = max(matches, key=lambda m: m.start())
    return int(match.group(1)), int(match.group(2))


def last_commentator(text: str) -> str | None:
    """The canonical key of the LAST commentator named in the text, or None.

    Ranks candidates by (position, alias length): position first so the most recent
    mention wins, alias length as the tie-break so "abhinavagupta" beats the
    "abhinav" that starts at the same offset. The old version broke out of a
    length-sorted loop, which made the winner depend on how long the alias was
    rather than where it appeared — arbitrary the moment a query named two people.

    Aliases are matched on a word boundary so "sivananda" is not found inside an
    unrelated word.
    """
    candidates = [
        (match.start(), alias_length, canonical)
        for pattern, alias_length, canonical in _ALIAS_PATTERNS
        if (match := pattern.search(text))
    ]
    return max(candidates)[2] if candidates else None


def parse_query_filters(query: str) -> dict:
    """Pull hard metadata constraints out of a natural-language query.

    Returns a plain dict of metadata field -> value (types matching what's stored
    in Chroma: chapter/verse are ints). Use to_chroma_where() to turn it into a
    `where` clause.
    """
    query_lower = query.lower()
    filters: dict = {}

    verse_ref = last_verse_ref(query_lower)
    if verse_ref:
        filters["chapter"], filters["verse"] = verse_ref
    else:
        chapter_only = CHAPTER_ONLY_RE.search(query_lower)
        if chapter_only:
            filters["chapter"] = int(chapter_only.group(1))

    commentator = last_commentator(query_lower)
    if commentator:
        filters["commentator"] = commentator

    return filters


LOCATION_FIELDS = ("chapter", "verse")

ANAPHOR_RE = re.compile(
    r"\b(?:that|this|these|those|the\s+same)\s+"
    r"(?:verse|chapter|passage|commentary|commentator|teaching|line|one|point|idea)s?\b"
    r"|\babout\s+(?:that|this|it)\b"
)

PRONOUNS = {
    "he", "him", "his", "she", "her", "hers", "they", "them", "their", "it", "its",
    "that", "this", "these", "those", "same",
}

TOPIC_STOPWORDS = {
    "a", "about", "an", "and", "any", "are", "as", "ask", "at", "be", "by", "can", "chapter",
    "commentary", "commentator", "did", "do", "does", "explain", "for", "from", "gita", "has",
    "have", "how", "in", "interpret", "is", "just", "krishna", "line", "me", "mean", "means",
    "more", "of", "on", "one", "or", "passage", "please", "point", "say", "says", "see", "so",
    "teach", "teaches", "teaching", "tell", "text", "than", "the", "then", "think", "to", "verse",
    "view", "was", "what", "when", "where", "which", "who", "why", "with", "write", "writes", "you",
}


def is_reference_back(question: str) -> bool:
    """True when this turn leans on the previous one instead of raising a new topic.

    Two signals: an explicit anaphor ("what about THAT verse?"), or no topic words at
    all once stopwords, pronouns and the commentator's name are removed ("what about
    Ramanuja?" -> nothing left, so it must mean the verse we were on).

    This gate exists because gap-filling inheritance alone was far too eager. A question
    naming no verse has ALL gaps, so "chapter 18 verse 66" pinned every later question to
    BG18.66 and the retriever returned one stale chunk for the rest of the session.
    Inheritance is for references BACK, so ANAPHOR_RE matches deictics only: phrases that
    can ONLY be read as pointing at what was just said.

    ANAPHOR_RE deliberately excludes bare pronouns. "his" in "what does Krishna say about
    his own divine nature?" refers to Krishna, not to the previous turn, and matching it
    pinned every such question to the last verse mentioned. Pronouns are instead treated as
    topicless words via PRONOUNS, so they signal a reference back only when the question
    raises no topic of its own. "the same" likewise requires a discourse noun after it, or
    "they hit the same difficulty" would inherit.

    TOPIC_STOPWORDS carry no topic of their own, which is what makes "what about Ramanuja?"
    count as a reference back while "what does the Gita say about anger?" does not.
    """
    lowered = question.lower()
    if ANAPHOR_RE.search(lowered):
        return True
    empty = TOPIC_STOPWORDS | PRONOUNS
    tokens = [token for token in re.findall(r"[a-z]+", lowered) if token not in empty]
    return not [token for token in tokens if token not in COMMENTATOR_ALIASES]


def conversational_query(history: list[dict], question: str) -> str:
    """The text to EMBED for a chat turn — history only when the turn refers back.

    One signal governs both halves of conversational retrieval. Freeing the hard
    filters was not enough on its own: prior turns still outweighed a short new
    question in the embedding (~8:1 even after truncation), so "what about anger?"
    kept pulling the previous verse back semantically. A question that stands on
    its own is now embedded on its own.
    """
    if not history or not is_reference_back(question):
        return question
    return rag.condense_retrieval_query(history, question)


def filter_context(history: list[dict], max_turns: int = rag.CHAT_HISTORY_TURNS) -> str:
    """Prior USER turns, chronological — the text "that verse" inherits filters from.

    Only what the user actually asked about counts as established. Assistant answers
    are excluded because parse_query_filters resolves the LAST mention in the string,
    and an answer that cites "3.37 and 2.62 and 5.23" in passing would otherwise
    redefine which verse the conversation is on.
    """
    recent = history[-2 * max_turns :]
    return " ".join(turn.get("content", "") for turn in recent if turn.get("role") == "user").strip()


def resolve_filters(question: str, context: str = "") -> dict:
    """Filters for a conversational turn: the CURRENT question wins, history only fills gaps.

    Retrieval in a chat condenses recent turns into the embedding query, which is
    right for semantics and wrong for hard filters — parsing the condensed blob let
    a stale "Sivananda ... 2.47" override a live "Shankara ... 18.66", so the
    retriever filtered away the very chunk the user asked for and the model reported
    Shankara never commented on 18.66. He did; it was never retrieved.

    So: parse the question alone, then inherit from context ONLY the fields the
    question left unspecified — that keeps genuine follow-ups ("what about verse
    18.66?" after naming a commentator) working.

    Gap-filling alone was still too eager: a question naming no verse has ALL gaps,
    so every new topic inherited the last verse and retrieval collapsed to that one
    chunk for the rest of the session. Inheritance now also requires the turn to
    actually refer back — see is_reference_back().
    """
    filters = parse_query_filters(question)
    if not context or not is_reference_back(question):
        return filters

    inherited = parse_query_filters(context)
    if not any(field in filters for field in LOCATION_FIELDS):
        for field in LOCATION_FIELDS:
            if field in inherited:
                filters[field] = inherited[field]
    if "commentator" not in filters and "commentator" in inherited:
        filters["commentator"] = inherited["commentator"]
    return filters


def to_chroma_where(filters: dict) -> dict | None:
    """Chroma rejects a multi-key `where` dict — >1 condition must be wrapped in $and."""
    if not filters:
        return None
    if len(filters) == 1:
        return {field: {"$eq": value} for field, value in filters.items()}
    return {"$and": [{field: {"$eq": value}} for field, value in filters.items()]}


def matches_filters(metadata: dict, filters: dict) -> bool:
    """Same predicate as to_chroma_where(), for filtering BM25 hits in Python."""
    return all(metadata.get(field) == value for field, value in filters.items())


RRF_K = 60
CANDIDATE_POOL_MULTIPLIER = 4


def dense_candidates(collection, query: str, pool: int, where: dict | None) -> tuple[list[str], dict[str, float]]:
    """Dense leg: bge query vector -> Chroma. Returns (ranked chunk ids, id -> distance).

    The query MUST go through rag.embed_query — the collection has no embedding
    function attached, so query_texts= would use Chroma's default 384-dim model
    against these 768-dim bge vectors. embed_query (not embed_texts) also applies
    bge's asymmetric query instruction prefix; documents are indexed without it.

    Only distances are requested: text and metadata are re-materialized from the BM25
    corpus, which is the same chunk set, so fetching them twice would be wasted transfer.
    """
    query_vector = rag.embed_query(query)
    results = collection.query(
        query_embeddings=[query_vector],
        n_results=min(pool, collection.count()),
        where=where,
        include=["distances"],
    )
    ids = results["ids"][0]
    distances = (results.get("distances") or [[]])[0]
    return ids, dict(zip(ids, distances))


def sparse_candidates(query: str, documents: list[rag.Document], index: BM25Okapi, pool: int, filters: dict) -> list[str]:
    """Sparse leg: BM25 over the same chunks. Returns ranked chunk ids.

    get_scores() scores the WHOLE corpus positionally, so rank the score array and
    apply the metadata filter while walking it (filtering after truncation could
    empty the pool).
    """
    scores = index.get_scores(tokenize(query))
    ranked_ids = []
    for position in np.argsort(scores)[::-1]:
        document = documents[position]
        if matches_filters(document.metadata, filters):
            ranked_ids.append(document.doc_id)
            if len(ranked_ids) >= pool:
                break
    return ranked_ids


def reciprocal_rank_fusion(ranked_id_lists: list[list[str]], k: int = RRF_K) -> list[tuple[str, float]]:
    """RRF: score(d) = sum over legs of 1/(k + rank_leg(d)), ranks 1-based.

    Rank-based, so it needs no score normalization between a cosine distance and
    an unbounded BM25 score. Iterates the UNION of ids once — a doc present in
    both legs must be counted once per leg, not once per appearance.

    k damps the fusion, flattening the gap between rank 1 and rank 2 so that agreement
    across legs matters more than one leg's confidence. RRF_K = 60 is the standard default.
    """
    ranks_by_leg = [{doc_id: rank for rank, doc_id in enumerate(ids, start=1)} for ids in ranked_id_lists]
    fused: dict[str, float] = {}
    for ranks in ranks_by_leg:
        for doc_id, rank in ranks.items():
            fused[doc_id] = fused.get(doc_id, 0.0) + 1.0 / (k + rank)
    return sorted(fused.items(), key=lambda item: item[1], reverse=True)


def retrieve_hybrid(
    collection,
    query: str,
    top_k: int = rag.RETRIEVAL_TOP_K,
    question: str | None = None,
    context: str | None = None,
) -> list[dict]:
    """Dense (bge/Chroma) + sparse (BM25) retrieval fused with RRF, under parsed filters.

    Returns the same shape as rag.retrieve() — {"text", "meta", "distance"} dicts —
    so it is a drop-in swap in eval/run.py and the generation path. "distance" is
    the dense cosine distance, or NaN for a hit only BM25 surfaced; "rrf_score" is
    the value the ranking is actually sorted by; "found_by" is which leg(s) surfaced
    it ("dense" | "bm25" | "both"), which is what leg-attribution stats count.

    `query` is what gets embedded and BM25-scored. `question` is the single live
    turn the hard filters come from — pass it in a chat, where `query` is a
    condensed blob of several turns. Defaults to `query` for one-shot callers.

    `context` is what a referring turn ("that verse") inherits filters FROM. It is
    separate from `query` on purpose: parse_query_filters takes the last mention in
    a string, and `query` ends with the assistant's prose, so any verse the model
    named in passing hijacked the filter. Pass prior USER turns instead.

    Each leg fetches CANDIDATE_POOL_MULTIPLIER x top_k candidates (at least 50) before
    fusing, so that a chunk ranked outside one leg's top_k can still be rescued by the
    other. Fusing only the final top_k would discard exactly the disagreements RRF exists
    to resolve.

    A fused id missing from the BM25 corpus means the collection changed under us
    mid-query, so it is skipped rather than reported with empty text.
    """
    filters = resolve_filters(
        question if question is not None else query,
        context=context if context is not None else query,
    )
    where = to_chroma_where(filters)
    pool = max(top_k * CANDIDATE_POOL_MULTIPLIER, 50)

    index, documents = get_bm25_index(collection)
    dense_ids, dense_distances = dense_candidates(collection, query, pool, where)
    sparse_ids = sparse_candidates(query, documents, index, pool, filters)

    documents_by_id = {document.doc_id: document for document in documents}
    dense_set, sparse_set = set(dense_ids), set(sparse_ids)
    hits = []
    for doc_id, rrf_score in reciprocal_rank_fusion([dense_ids, sparse_ids]):
        document = documents_by_id.get(doc_id)
        if document is None:
            continue
        in_dense, in_sparse = doc_id in dense_set, doc_id in sparse_set
        hits.append(
            {
                "text": document.text,
                "meta": document.metadata,
                "distance": dense_distances.get(doc_id, float("nan")),
                "rrf_score": rrf_score,
                "found_by": "both" if in_dense and in_sparse else ("dense" if in_dense else "bm25"),
                "filters": filters,
            }
        )
        if len(hits) >= top_k:
            break
    return hits


def retrieve(
    collection,
    query: str,
    top_k: int = rag.RETRIEVAL_TOP_K,
    method: str | None = None,
    question: str | None = None,
    context: str | None = None,
) -> list[dict]:
    """The single retrieval entry point for the CLI, API, UI and eval harness.

    Switching retriever is therefore one env var rather than an edit in four callers:
    RETRIEVAL_METHOD = hybrid (default) | dense | graph.

    An explicit `method` argument always wins. Otherwise RETRIEVAL_METHOD is read from the
    environment on EVERY call rather than bound once at import, so a caller that changes it
    at runtime takes effect immediately. Callers that must not be downgraded by a stray
    environment variable pass `method` explicitly — app/chat.py and scripts/parajnana.py
    both pin "hybrid" that way.
    """
    method = (method or os.getenv("RETRIEVAL_METHOD", "hybrid")).lower()
    if method == "dense":
        return rag.retrieve(collection, query, top_k)
    if method == "graph":
        from graph_retrieval import retrieve_graph

        return retrieve_graph(collection, query, top_k)
    return retrieve_hybrid(collection, query, top_k, question=question, context=context)