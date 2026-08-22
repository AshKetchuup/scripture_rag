"""Scaffold verse slides for the learning layer from the raw Gita corpus.

Usage:
    python scripts/scaffold_verses.py 3.9 4.7 4.8

Prints slide JSON objects (variant "verse") for each chapter.verse reference,
pulling the transliteration and an English translation from data/raw/. Paste
the output into a level's "slides" array in web/src/content/gita.json and
edit the note by hand.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

RAW = Path(__file__).resolve().parent.parent / "data" / "raw"
TRANSLATORS = ("purohit", "siva", "san", "gambir")


def verse_slide(chapter: int, verse: int) -> dict[str, object]:
    path = RAW / f"bhagavadgita_chapter_{chapter}_slok_{verse}.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    translation = ""
    for key in TRANSLATORS:
        entry = data.get(key)
        if isinstance(entry, dict) and isinstance(entry.get("et"), str):
            translation = entry["et"].strip()
            break
    return {
        "id": f"verse-{chapter}-{verse}",
        "kind": "info",
        "payload": {
            "variant": "verse",
            "ref": f"Bhagavad Gītā {chapter}.{verse}",
            "sanskrit": str(data.get("transliteration", "")).strip(),
            "translation": translation,
            "note": "",
        },
    }


def main() -> None:
    refs = sys.argv[1:]
    if not refs:
        sys.exit("usage: scaffold_verses.py <chapter.verse> [...]")
    slides = []
    for ref in refs:
        chapter, verse = ref.split(".")
        slides.append(verse_slide(int(chapter), int(verse)))
    print(json.dumps(slides, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
