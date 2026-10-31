"""
The two sides of a benchmark conversation: Jnana (the agent under test) and the user.

    JnanaAgent      one chat turn through the SAME code the web app runs (app/chat.py):
                    conversational hybrid retrieval, then multi-turn Gemini generation.
                    Benchmarking a copy of the pipeline would measure the copy.
    SimulatedUser   an LLM playing a person with a goal it may not state all at once,
                    τ-bench style. It sees the task's instruction; Jnana never does. It
                    ends the chat by sending ###STOP###.
    ScriptedUser    replays task["scripted_turns"] word for word. No user LLM, so the
                    only randomness left is generation. Cheaper, and good for checking a
                    retrieval change against fixed follow-ups.
"""

from __future__ import annotations

import sys
from pathlib import Path

TAU_DIR = Path(__file__).resolve().parent
ROOT = TAU_DIR.parent.parent
for path in (ROOT / "src", ROOT / "app"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

STOP = "###STOP###"

USER_SYSTEM_PROMPT = """You are role-playing a person chatting with Jnana, an assistant that answers questions about the Bhagavad Gita using classical commentaries (Shankara, Ramanuja, Prabhupada, Abhinavagupta, Sivananda).

Your hidden instruction, which describes who you are and what you want:
{instruction}

Rules:
- Write ONLY your next message to Jnana, in the first person, as this person. One to three sentences. No quotation marks, no stage directions, no role labels.
- Do not paste the instruction. Reveal what you want the way a real person would: start with the opening the instruction describes, and bring up the rest only as the conversation reaches it.
- Never invent verse numbers or facts that are not in your instruction.
- React to what Jnana actually said. If it missed part of what you wanted, ask for that part.
- When everything in your instruction has been covered, or Jnana has clearly failed to help after you asked again, reply with exactly {stop} and nothing else."""


class JnanaAgent:
    """Answers one turn the way POST /chat/stream does."""

    def __init__(self, top_k: int | None = None, commentator_count: int = 3):
        import chat  # app/chat.py
        import embeddings as rag

        self.chat = chat
        self.rag = rag
        self.top_k = top_k or rag.RETRIEVAL_TOP_K
        self.commentator_count = commentator_count
        rag.require_generation_key()
        self.collection = rag.get_chroma_collection()
        if self.collection.count() == 0:
            raise RuntimeError("the Chroma index is empty: build it first with python src/embeddings.py")

    @property
    def model(self) -> str:
        return self.rag.CHAT_MODEL

    def respond(self, history: list[dict], message: str) -> tuple[str, list[list[str]]]:
        """history: prior {role, content} turns. Returns (answer, [[verse_id, commentator], ...])."""
        prior = [self.chat.Message(**turn) for turn in history]
        hits = self.chat.retrieve_hits(
            self.collection, message, self.top_k, prior, commentator_count=self.commentator_count
        )
        messages = [*prior, self.chat.Message(role="user", content=message)]
        answer = "".join(self.chat.generate_tokens(messages, hits))
        sources = [[hit["meta"].get("_id"), hit["meta"].get("commentator")] for hit in hits]
        return answer, sources


class SimulatedUser:
    """A Gemini-played user. temperature=1.0 on purpose: τ-bench's point is that the same
    goal arrives worded differently each time, and the agent should cope every time."""

    def __init__(self, model: str | None = None, temperature: float = 1.0):
        import embeddings as rag

        self.rag = rag
        self.model = model or rag.CHAT_MODEL
        self.temperature = temperature
        rag.require_generation_key()

    def next_message(self, task: dict, history: list[dict]) -> str:
        from google.genai import types
        from tenacity import retry, retry_if_exception, stop_after_attempt, wait_exponential

        # Roles flip: Jnana's answers are what this model is "replying to".
        contents = [types.Content(role="user", parts=[types.Part(text="(Start the conversation.)")])]
        for turn in history:
            role = "model" if turn["role"] == "user" else "user"
            contents.append(types.Content(role=role, parts=[types.Part(text=turn["content"])]))

        config = types.GenerateContentConfig(
            system_instruction=USER_SYSTEM_PROMPT.format(instruction=task["instruction"], stop=STOP),
            temperature=self.temperature,
        )

        @retry(
            retry=retry_if_exception(self.rag.is_retryable_error),
            wait=wait_exponential(min=2, max=30),
            stop=stop_after_attempt(5),
            reraise=True,
        )
        def call() -> str:
            response = self.rag.gemini_client().models.generate_content(
                model=self.model, contents=contents, config=config
            )
            return (response.text or "").strip()

        return call()


class ScriptedUser:
    model = "scripted"

    def next_message(self, task: dict, history: list[dict]) -> str:
        turns = task.get("scripted_turns") or []
        index = sum(1 for turn in history if turn["role"] == "user")
        return turns[index] if index < len(turns) else STOP
