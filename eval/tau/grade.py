"""
Grade one conversation (a "trial") against its task. Deterministic, no LLM.

τ-bench grades a trial by comparing the database the agent left behind with the one the
task expects: reward 1 if they match, else 0. Jnana has no database; what it leaves behind
is a set of answers with inline citations and the passages it retrieved for each turn.
So a trial passes when ALL of these hold:

    grounded     every citation points at a verse (and commentator, if named) that was
                 retrieved in that turn or an earlier one. Citing something the model was
                 never shown is a hallucinated source, the worst failure for a RAG app.
    must_cite    each group in task["expect"]["must_cite"] has at least one verse cited.
                 A group is an any-of list, so a task with two topics has two groups.
    attributed   each {verses, commentator} in task["expect"]["must_attribute"] has a
                 citation that names that commentator on one of those verses. This is
                 what catches "the app says Shankara never commented on 18.66".

Diagnostics that are NOT part of the reward, but say where a failure came from:

    retrieved    each must_cite group had a verse among the retrieved sources. If this is
                 true and must_cite is false, retrieval did its job and generation dropped
                 it; if this is false, no prompt change will fix the trial.
    user_stopped the simulated user ended the chat themselves (###STOP###), rather than
                 hitting max_turns. A low rate means users are not getting what they want.
"""

from __future__ import annotations

from citations import Citation, parse_citations


def _cited(citations: list[Citation]) -> set[str]:
    return {verse for citation in citations for verse in citation.verse_ids}


def _ungrounded(citation: Citation, sources: set[tuple[str, str]]) -> bool:
    """True when nothing retrieved so far backs this citation."""
    for verse in citation.verse_ids:
        for source_verse, source_commentator in sources:
            if source_verse == verse and citation.commentator in (None, source_commentator):
                return False
    return True


def grade_trial(task: dict, turns: list[dict], user_stopped: bool) -> dict:
    """turns: [{"user": str, "answer": str, "sources": [[verse_id, commentator], ...]}, ...]"""
    expect = task.get("expect", {})
    seen_sources: set[tuple[str, str]] = set()
    all_citations: list[Citation] = []
    ungrounded: list[str] = []

    for turn in turns:
        seen_sources.update((verse, commentator) for verse, commentator in turn["sources"])
        citations = parse_citations(turn["answer"])
        all_citations.extend(citations)
        ungrounded.extend(citation.raw for citation in citations if _ungrounded(citation, seen_sources))

    cited = _cited(all_citations)
    retrieved = {verse for verse, _ in seen_sources}
    groups = expect.get("must_cite", [])

    missing_cite = [group for group in groups if not cited & set(group)]
    missing_retrieval = [group for group in groups if not retrieved & set(group)]
    missing_attribution = [
        rule
        for rule in expect.get("must_attribute", [])
        if not any(
            citation.commentator == rule["commentator"] and set(citation.verse_ids) & set(rule["verses"])
            for citation in all_citations
        )
    ]

    checks = {
        "grounded": not ungrounded,
        "must_cite": not missing_cite,
        "attributed": not missing_attribution,
    }
    return {
        "reward": int(all(checks.values())),
        **checks,
        "retrieved": not missing_retrieval,
        "user_stopped": user_stopped,
        "n_turns": len(turns),
        "n_citations": len(all_citations),
        "ungrounded": sorted(set(ungrounded)),
        "missing_cite": missing_cite,
        "missing_attribution": missing_attribution,
    }
