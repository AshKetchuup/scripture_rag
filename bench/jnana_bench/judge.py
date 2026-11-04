"""An LLM judge for graders that need one (plumbing only: you write the rubric).

Two safeguards, both about not fooling yourself:

- The judge must be a different model from the one being tested. A model grades its own
  family's answers more kindly. `ask_judge` refuses a judge that matches the agent model
  unless BENCH_ALLOW_SELF_JUDGE=1, and says so in the result file when you do.
- Temperature is 0 and the reply is parsed as JSON so a verdict is a field, not a vibe.
"""

from __future__ import annotations

import json
import os
import re


class JudgeConfigError(RuntimeError):
    pass


def judge_model() -> str:
    model = os.getenv("BENCH_JUDGE_MODEL", "").strip()
    if not model:
        raise JudgeConfigError(
            "BENCH_JUDGE_MODEL is not set. Use a model from a different family than the agent under test, "
            "for example a Claude model when the agent is Gemini."
        )
    agent = os.getenv("BENCH_AGENT_MODEL", "").strip()
    if agent and agent == model and os.getenv("BENCH_ALLOW_SELF_JUDGE") != "1":
        raise JudgeConfigError(f"The judge ({model}) is the same model as the agent under test. Pick another.")
    return model


def ask_judge(system: str, user: str) -> dict:
    """Send one rubric and one transcript to the judge; return its JSON reply as a dict."""
    import litellm

    response = litellm.completion(
        model=judge_model(),
        temperature=0,
        messages=[
            {"role": "system", "content": system + "\nReply with one JSON object and nothing else."},
            {"role": "user", "content": user},
        ],
    )
    content = response.choices[0].message.content or ""
    match = re.search(r"\{.*\}", content, re.DOTALL)
    if not match:
        raise ValueError(f"judge did not return JSON: {content[:200]!r}")
    return json.loads(match.group(0))
