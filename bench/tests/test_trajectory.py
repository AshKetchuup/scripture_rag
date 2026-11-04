import pytest

from jnana_bench.trajectory import Citation, first_sentence, parse_citations


@pytest.mark.parametrize(
    "text,expected",
    [
        ("Act without attachment (2.47, Shankara).", [("BG2.47", "sankar")]),
        ("See (BG2.47, Ramanuja) and (4.7, Prabhupada).", [("BG2.47", "raman"), ("BG4.7", "prabhu")]),
        ("A range (2.47-49, Shankara).", [("BG2.47", "sankar"), ("BG2.48", "sankar"), ("BG2.49", "sankar")]),
        ("Two voices (2.20, Shankara and Ramanuja).", [("BG2.20", "sankar"), ("BG2.20", "raman")]),
        ("Bracket form [BG2.47 | Sivananda].", [("BG2.47", "siva")]),
        ("Unknown commentator (2.47, Aristotle).", [("BG2.47", None)]),
        ("No citation here. In 2008 prices rose (and fell).", []),
        ("A reversed range (2.49-47, Shankara).", [("BG2.49", "sankar")]),
    ],
)
def test_parse_citations(text, expected):
    assert [(c.verse_id, c.commentator_key) for c in parse_citations(text)] == expected


def test_first_sentence():
    assert first_sentence("The Gita does not address Bitcoin. It does speak to detachment.") == "The Gita does not address Bitcoin."
    assert first_sentence("One sentence only") == "One sentence only"
    assert first_sentence("  Padded.  Next.") == "Padded."
