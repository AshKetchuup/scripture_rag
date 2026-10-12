"""The dash filter must be wired into every generation path, not just correct on its own."""

import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import embeddings as rag  # noqa: E402

EM = "—"
HITS = [{"meta": {"_id": "BG2.47", "commentator": "sankar"}, "text": "karmany evadhikaras te"}]

# Chunks as a provider streams them: the dash sits alone, and its spaces land in neighbours.
CHUNKS = ["**Act fully**", " ", EM, " and let go", f" of the outcome {EM}", " verse 2.47", "–", "48."]
EXPECTED = "**Act fully**, and let go of the outcome, verse 2.47-48."


class FakeGemini:
    """Stands in for google.genai.Client: streaming and non-streaming."""

    def __init__(self, chunks):
        self.models = SimpleNamespace(
            generate_content_stream=lambda **_: (SimpleNamespace(text=c) for c in chunks),
            generate_content=lambda **_: SimpleNamespace(text="".join(chunks)),
        )


def use_fake_gemini(monkeypatch):
    monkeypatch.setattr(rag, "CHAT_PROVIDER", "gemini")
    monkeypatch.setattr(rag, "gemini_client", lambda: FakeGemini(CHUNKS))


def test_chat_stream_has_no_dashes(monkeypatch):
    use_fake_gemini(monkeypatch)
    pieces = list(rag.generate_chat_answer_stream([], "what is karma yoga?", HITS))
    assert "".join(pieces) == EXPECTED
    assert not any(EM in p or "–" in p for p in pieces)


def test_single_shot_answer_has_no_dashes(monkeypatch):
    use_fake_gemini(monkeypatch)
    assert rag.generate_answer("what is karma yoga?", HITS) == EXPECTED


def test_web_chat_fallback_streamer_is_filtered(monkeypatch):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from app import chat

    use_fake_gemini(monkeypatch)
    monkeypatch.delattr(rag, "generate_chat_answer_stream")  # force the fallback path
    messages = [chat.Message(role="user", content="what is karma yoga?")]
    assert "".join(chat.generate_tokens(messages, HITS)) == EXPECTED


def test_answer_words_adds_a_length_line_to_the_user_prompt_only_when_given():
    assert "Length:" not in rag.build_user_prompt("q", HITS)
    assert "Length: about 80 words" in rag.build_user_prompt("q", HITS, answer_words=80)
