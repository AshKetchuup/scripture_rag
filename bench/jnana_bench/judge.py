"""The LLM judge, as plumbing: model choice, retries, strict JSON, and a reply cache.

Rules this module enforces, all about not fooling yourself:

- The judge must not be the model under test. A model grades its own family's answers
  more kindly. A judge equal to BENCH_AGENT_MODEL (or to the product's LLM_MODEL) is
  refused unless BENCH_ALLOW_SELF_JUDGE=1.
- Temperature 0, JSON reply, every required key present with the right type. A reply that
  does not validate is an error, never a guess; the grader reports the run as UNSCORED.
- Replies are cached on disk by (model, rubric text, input). Re-grading a saved run after
  editing a grader costs nothing, and the same input always gets the same verdict.
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import os
import re
import time
from pathlib import Path
from typing import Callable

import jnana_bench


class JudgeUnavailable(RuntimeError):
    """No usable judge is configured. Graders turn this into UNSCORED, not into a pass or a fail."""


class JudgeReplyError(ValueError):
    """The judge answered, but not in the required shape."""


JudgeConfigError = JudgeUnavailable  # name used by the first version of this module

Client = Callable[[str, str, str], str]  # (model, system prompt, user prompt) -> raw reply text

_client: Client | None = None
_client_model: str | None = None
_use_cache = True
_memory: dict[str, dict] | None = None
_disabled = False


@contextlib.contextmanager
def disabled():
    """Inside this block every judge call raises JudgeUnavailable, so graders report UNSCORED for the
    judged part and still apply their deterministic checks. Used for `--no-judge` reports."""
    global _disabled
    previous, _disabled = _disabled, True
    try:
        yield
    finally:
        _disabled = previous


def set_client(client: Client | None, model: str = "test-judge", cache: bool = False) -> None:
    """Replace the real model call (tests, calibration with a scripted judge). Pass None to restore."""
    global _client, _client_model, _use_cache
    _client, _client_model, _use_cache = client, (model if client else None), (cache if client else True)


def _normalise(model: str) -> str:
    return model.strip().lower().split("/", 1)[-1]


def judge_model() -> str:
    if _disabled:
        raise JudgeUnavailable("judge disabled for this report (--no-judge)")
    if _client_model:
        return _client_model
    model = os.getenv("BENCH_JUDGE_MODEL", "").strip()
    if not model:
        raise JudgeUnavailable(
            "BENCH_JUDGE_MODEL is not set. Use a model from a different family than the agent under test."
        )
    tested = {_normalise(m) for m in (os.getenv("BENCH_AGENT_MODEL", ""), os.getenv("LLM_MODEL", "")) if m.strip()}
    if _normalise(model) in tested and os.getenv("BENCH_ALLOW_SELF_JUDGE") != "1":
        raise JudgeUnavailable(f"The judge ({model}) is the model under test. Pick a different one.")
    return model


# ---- cache ---------------------------------------------------------------------------------------
def cache_path() -> Path:
    return Path(os.getenv("BENCH_JUDGE_CACHE") or jnana_bench.BENCH_DIR / ".judge_cache.jsonl")


def _cache() -> dict[str, dict]:
    global _memory
    if _memory is None:
        _memory = {}
        path = cache_path()
        if path.is_file():
            for line in path.read_text(encoding="utf-8").splitlines():
                try:
                    row = json.loads(line)
                    _memory[row["key"]] = row["reply"]
                except (json.JSONDecodeError, KeyError):
                    continue
    return _memory


def reset_cache() -> None:
    global _memory
    _memory = None


def _remember(key: str, reply: dict) -> None:
    _cache()[key] = reply
    path = cache_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps({"key": key, "reply": reply}, ensure_ascii=False) + "\n")


# ---- calling the judge -----------------------------------------------------------------------------
def _litellm_client(model: str, system: str, user: str) -> str:
    import litellm

    response = litellm.completion(
        model=model,
        temperature=0,
        max_tokens=1500,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
    )
    return response.choices[0].message.content or ""


def _parse(raw: str) -> dict:
    match = re.search(r"\{.*\}", raw, re.DOTALL)
    if not match:
        raise JudgeReplyError(f"no JSON object in the judge's reply: {raw[:160]!r}")
    try:
        parsed = json.loads(match.group(0))
    except json.JSONDecodeError as error:
        raise JudgeReplyError(f"invalid JSON from the judge: {error}") from error
    if not isinstance(parsed, dict):
        raise JudgeReplyError("the judge's JSON is not an object")
    return parsed


def _validate(reply: dict, require: dict[str, type]) -> None:
    for name, kind in require.items():
        if name not in reply:
            raise JudgeReplyError(f"missing key '{name}' in the judge's reply")
        value = reply[name]
        # bool is a subclass of int in Python; accept only a real bool where bool is required.
        if kind is bool and not isinstance(value, bool):
            raise JudgeReplyError(f"'{name}' must be true or false, got {value!r}")
        if kind is not bool and not isinstance(value, kind):
            raise JudgeReplyError(f"'{name}' must be {kind.__name__}, got {type(value).__name__}")


def ask_judge(system: str, user: str, require: dict[str, type], attempts: int = 3) -> dict:
    """One rubric, one input, one validated JSON reply."""
    model = judge_model()
    key = hashlib.sha256("\x00".join((model, system, user)).encode("utf-8")).hexdigest()
    if _use_cache and key in _cache():
        return _cache()[key]

    client = _client or _litellm_client
    last: Exception | None = None
    for attempt in range(attempts):
        try:
            reply = _parse(client(model, system, user))
            _validate(reply, require)
        except JudgeReplyError as error:
            last = error
            user_retry = user + "\n\nYour previous reply was not valid. Reply with one JSON object with exactly the requested keys."
            user = user_retry if attempt == 0 else user
            continue
        except Exception as error:  # network, rate limit, provider error
            last = error
            time.sleep(min(2**attempt, 8))
            continue
        if _use_cache:
            _remember(key, reply)
        return reply
    if isinstance(last, JudgeReplyError):
        raise last
    raise JudgeUnavailable(f"the judge could not be reached after {attempts} attempts: {last}")
