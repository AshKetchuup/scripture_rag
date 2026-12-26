"""
The concept lexicon: which words, in which language, name the same idea.

The data is src/concepts.json, meant to be edited by hand. Each concept lists:

    forms   words that name it in the English commentaries ("surrender*", "saranagati")
    stems   how its Sanskrit words START in the romanised verse ("sarana", "prapady")
    ask     everyday words a reader types ("let go"); matched in questions only

Matching is on diacritic-folded tokens, and the LONGEST phrase wins and consumes its
words, so "karma yoga" counts as karma-yoga and not also as action and yoga.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from retrieval import fold_diacritics

LEXICON_PATH = Path(__file__).resolve().parent / "concepts.json"


@dataclass(frozen=True)
class Mention:
    concept: str
    form: str  # the words as they appear, folded and lowercased
    start: int  # character span in the text that was searched
    end: int


class Lexicon:
    def __init__(self, data: dict):
        self.version: str = data["version"]
        self.groups: dict[str, str] = data["groups"]
        self.concepts: dict[str, dict] = {concept["id"]: concept for concept in data["concepts"]}
        self._corpus = self._compile(("forms",))
        self._query = self._compile(("forms", "ask"))
        self._stems = [
            (fold(stem), concept_id) for concept_id, concept in self.concepts.items() for stem in concept["stems"]
        ]

    def _compile(self, fields: tuple[str, ...]) -> tuple[dict[str, list], dict[str, list]]:
        """Phrases keyed by their first word: one dict for whole words, one for "prefix*"."""
        exact: dict[str, list] = {}
        prefix: dict[str, list] = {}
        for concept_id, concept in self.concepts.items():
            for field in fields:
                for form in concept[field]:
                    words = tuple(re.findall(r"\w+\*?", fold(form)))
                    first = words[0]
                    table, key = (prefix, first[:-1]) if first.endswith("*") else (exact, first)
                    table.setdefault(key, []).append((words, concept_id))
        return exact, prefix

    def mentions(self, text: str, query: bool = False) -> list[Mention]:
        """Every concept named in English prose, in reading order."""
        exact, prefix = self._query if query else self._corpus
        spans = [(fold(m.group()), m.start(), m.end()) for m in re.finditer(r"\w+", text)]
        words = [word for word, _, _ in spans]
        found: list[Mention] = []
        position = 0
        while position < len(words):
            best_length, best_concepts = 0, []
            for phrase, concept_id in _starting_with(words[position], exact, prefix):
                length = len(phrase)
                if length < best_length or not _phrase_matches(phrase, words, position):
                    continue
                if length > best_length:
                    best_length, best_concepts = length, []
                if concept_id not in best_concepts:
                    best_concepts.append(concept_id)
            if not best_length:
                position += 1
                continue
            last = position + best_length - 1
            form = " ".join(words[position : last + 1])
            found.extend(Mention(c, form, spans[position][1], spans[last][2]) for c in best_concepts)
            position += best_length
        return found

    def in_verse(self, transliteration: str) -> set[str]:
        """Concepts whose Sanskrit words appear in the romanised verse itself."""
        words = re.findall(r"\w+", fold(transliteration))
        return {concept_id for stem, concept_id in self._stems if any(word.startswith(stem) for word in words)}


def _starting_with(word: str, exact: dict, prefix: dict):
    yield from exact.get(word, ())
    for end in range(2, len(word) + 1):
        yield from prefix.get(word[:end], ())


def _phrase_matches(phrase: tuple[str, ...], words: list[str], position: int) -> bool:
    if position + len(phrase) > len(words):
        return False
    return all(
        word.startswith(part[:-1]) if part.endswith("*") else word == part
        for part, word in zip(phrase, words[position:])
    )


@lru_cache(maxsize=100_000)
def fold(text: str) -> str:
    return fold_diacritics(text).lower()


@lru_cache(maxsize=1)
def load_lexicon(path: Path = LEXICON_PATH) -> Lexicon:
    return Lexicon(json.loads(path.read_text(encoding="utf-8")))


def extract_concepts(text: str, lexicon: Lexicon | None = None, query: bool = False) -> Counter:
    """Concept id -> number of times the text names it."""
    lexicon = lexicon or load_lexicon()
    return Counter(mention.concept for mention in lexicon.mentions(text, query=query))
