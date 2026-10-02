"""Unit tests for src/dashes.py. Run:  python -m pytest tests -q"""

import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import pytest  # noqa: E402
from dashes import DashFilter, strip_dashes, strip_dashes_stream  # noqa: E402

EM, EN = "\u2014", "\u2013"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        # em dash between words becomes a comma
        (f"Act without attachment {EM} the result is not yours.", "Act without attachment, the result is not yours."),
        (f"attachment{EM}the result", "attachment, the result"),
        # digit ranges keep their meaning
        (f"verse 2.47{EN}48", "verse 2.47-48"),
        (f"roughly 350 {EN} 600 words", "roughly 350-600 words"),
        # no doubled punctuation
        (f"yes, {EM} and so", "yes, and so"),
        (f"(see 2.47 {EM})", "(see 2.47)"),
        (f"a {EM}, b", "a, b"),
        # line start and line end
        (f"{EM} Krishna answers", "Krishna answers"),
        (f"first\n{EM} second", "first\nsecond"),
        (f"trailing {EM}\nnext", "trailing\nnext"),
        # runs of dashes
        (f"wait {EM}{EM} what", "wait, what"),
        # nothing to do
        ("plain text, with commas.", "plain text, with commas."),
        ("a hyphen-ated word and 5-6", "a hyphen-ated word and 5-6"),
        ("", ""),
    ],
)
def test_strip_dashes(raw: str, expected: str) -> None:
    assert strip_dashes(raw) == expected


def test_dash_at_the_very_end_is_dropped() -> None:
    assert strip_dashes(f"unfinished thought {EM}") == "unfinished thought"
    assert strip_dashes(f"unfinished thought {EM} ") == "unfinished thought"


def test_no_dash_survives() -> None:
    text = f"a {EM} b {EN} c{EM}d 1{EN}2 {EM}{EN} e\n{EM} f {EM}\n"
    out = strip_dashes(text)
    assert EM not in out and EN not in out


def test_dash_at_chunk_boundaries() -> None:
    # The space before the dash arrives in one chunk, the dash in the next.
    assert "".join(strip_dashes_stream(["attachment ", f"{EM} the result"])) == "attachment, the result"
    # The dash ends a chunk and its trailing space starts the next.
    assert "".join(strip_dashes_stream([f"attachment {EM}", " the result"])) == "attachment, the result"
    # A digit range split on the dash.
    assert "".join(strip_dashes_stream(["2.47", EN, "48"])) == "2.47-48"
    # A dash that is the whole chunk.
    assert "".join(strip_dashes_stream(["word", " ", EM, " ", "next"])) == "word, next"


def test_held_tail_is_released_when_text_continues() -> None:
    f = DashFilter()
    assert f.feed("hello ") == "hello"  # trailing space held in case a dash follows
    assert f.feed("world") == " world"  # released once it is clear no dash follows


@pytest.mark.parametrize("seed", range(40))
def test_output_is_independent_of_chunking(seed: int) -> None:
    rng = random.Random(seed)
    alphabet = ["a", "b", "7", "9", ".", ",", ")", "\n", " ", " ", "\t", EM, EN, "word", "2.47"]
    text = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 120)))

    expected = strip_dashes(text)
    # split into random chunks, including empty ones
    chunks, i = [], 0
    while i < len(text):
        step = rng.randint(0, 6)
        chunks.append(text[i : i + step])
        i += step
    assert "".join(strip_dashes_stream(chunks)) == expected
    assert EM not in expected and EN not in expected
