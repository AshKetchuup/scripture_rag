import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import build_graph as bg
import embeddings as rag

KNOWN = {f"BG{c}.{v}" for c in range(1, 19) for v in range(1, 79)}
PAD = "x" * 60 + " "


def refs(text, src="BG2.47"):
    return dict((t, k) for k, t in bg.extract_refs(PAD + text, src, KNOWN))


def test_explicit_gita_ref_is_cites():
    assert refs("as in (Bg. 18.69) the Lord says") == {"BG18.69": "CITES"}


def test_other_works_are_not_gita_edges():
    assert refs("(V. P., 1.17.39)") == {}
    assert refs("(Sve. U., 6.7)") == {}
    assert refs("Praśna Upaniṣad 4.9) it is") == {}


def test_bare_ref_with_intro_word_is_kept():
    assert refs("(see 3.28); and also (cf. 3.5)") == {"BG3.28": "CITES_BARE", "BG3.5": "CITES_BARE"}


def test_navigation_notes_are_see_also_and_ranges_ignored():
    assert refs("See Comment under 2.6") == {"BG2.6": "SEE_ALSO"}
    assert refs("The commentary starts from 2.10.") == {"BG2.10": "SEE_ALSO"}
    assert refs("4.29 - 4.30 Other Karma Yogins") == {}


def test_unknown_and_self_refs_dropped():
    assert refs("Bg. 99.99") == {}
    assert refs("Bg. 2.47", src="BG2.47") == {}


def _doc(vid, com, text):
    return rag.Document(text=f"verse\n||\n{text}", doc_id=f"{vid}::{com}",
                        metadata={"commentator": com, "chapter": int(vid[2:].split('.')[0]), "verse": 1})


def test_graph_shape_and_roundtrip(tmp_path):
    docs = [_doc("BG2.47", "raman", PAD + "(Bg. 18.66)"), _doc("BG18.66", "sankar", "none")]
    g = bg.build_graph(docs)
    assert g.nodes["BG2.47"]["type"] == "verse" and g.nodes["BG2.47::raman"]["type"] == "chunk"
    assert g["BG2.47"]["BG18.66"]["type"] == "CITES"
    assert g["BG2.47::raman"]["BG2.47"]["type"] == "COMMENTS_ON"
    p = tmp_path / "g.graphml"
    bg.save_graph(g, p)
    h = bg.load_graph(p)
    assert h["BG2.47"]["BG18.66"]["weight"] == 1.0 and h.number_of_edges() == g.number_of_edges()
