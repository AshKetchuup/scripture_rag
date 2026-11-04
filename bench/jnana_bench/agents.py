"""The agent under test: Jnana's own retrieve-then-generate pipeline.

`JnanaPipelineAgent` is NOT a tool-calling LLM loop. It runs the same two steps the
product runs per turn:

    1. retrieve  - `retrieval.conversational_query` / `filter_context`, then hybrid search
    2. generate  - `rag.generate_chat_answer_stream` with the product's own system prompt

The only difference from the product is that step 1 is issued as a `search_passages` tool
call through the benchmark environment instead of being a direct function call. That puts
the passages the model was shown into the saved trajectory, which is what lets a grader
ask "was this citation supported by what was retrieved?". The retrieval call, the
prompt, the model and the post-processing are the product's.

The comparison baseline is tau2's stock `llm_agent` given the same tools and the policy
in `domain/policy.md`: a generic tool-calling agent. Run both on the same tasks.
"""

from __future__ import annotations

import json
import os
from typing import Optional

from pydantic import BaseModel, Field

from tau2.agent.base_agent import HalfDuplexAgent, ValidAgentInputMessage
from tau2.data_model.message import (
    AssistantMessage,
    Message,
    MultiToolMessage,
    ToolCall,
    ToolMessage,
    UserMessage,
)
from tau2.environment.tool import Tool

from jnana_bench import corpus

TOP_K = int(os.getenv("RETRIEVAL_TOP_K", "5"))


class PipelineState(BaseModel):
    turns: list[dict] = Field(default_factory=list, description="Finished turns as {role, content}")
    pending_question: Optional[str] = None
    calls_made: int = 0


class AgentError(Exception):
    pass


def _model_name(llm: Optional[str]) -> str:
    """'gemini/gemini-flash-lite-latest' -> 'gemini-flash-lite-latest'.

    The runner passes LiteLLM-style names; the product calls the provider SDK directly
    and wants the bare model id. The PROVIDER is always the product's own LLM_PROVIDER."""
    if not llm:
        return corpus.rag.CHAT_MODEL
    return llm.split("/", 1)[1] if "/" in llm else llm


def _hits_from_tool_message(message: ToolMessage) -> list[dict]:
    """Rebuild the `{"text", "meta"}` hits generation expects from the tool's JSON."""
    if message.error:
        raise AgentError(f"search_passages failed: {message.content}")
    passages = json.loads(message.content or "[]")
    return [
        {
            "text": passage["text"],
            "meta": {
                "_id": passage["verse_id"],
                "chapter": passage["chapter"],
                "verse": passage["verse"],
                "commentator": passage["commentator_key"],
            },
        }
        for passage in passages
    ]


class JnanaPipelineAgent(HalfDuplexAgent[PipelineState]):
    def __init__(self, tools: list[Tool], domain_policy: str, llm: Optional[str] = None, **_ignored):
        super().__init__(tools=tools, domain_policy=domain_policy)
        self.model = _model_name(llm)

    def get_init_state(self, message_history: Optional[list[Message]] = None) -> PipelineState:
        """tau2 opens every conversation with a canned assistant greeting ("Hi! How can I help you
        today?") and hands it over as history. The product has no such greeting, and feeding it
        in would change retrieval (a non-empty history makes the query condense) and generation
        (a stray first assistant turn). Turns are therefore counted from the first USER message."""
        state = PipelineState()
        started = False
        for message in message_history or []:
            if isinstance(message, UserMessage) and message.content:
                started = True
                state.turns.append({"role": "user", "content": message.content})
            elif started and isinstance(message, AssistantMessage) and message.content:
                state.turns.append({"role": "assistant", "content": message.content})
        return state

    def generate_next_message(
        self, message: ValidAgentInputMessage, state: PipelineState
    ) -> tuple[AssistantMessage, PipelineState]:
        if isinstance(message, MultiToolMessage):
            message = message.tool_messages[-1]
        if isinstance(message, UserMessage):
            return self._ask_retrieval(message, state), state
        if isinstance(message, ToolMessage):
            return self._answer(message, state), state
        raise AgentError(f"unexpected message type {type(message).__name__}")

    # -- step 1 -------------------------------------------------------------------
    def _ask_retrieval(self, message: UserMessage, state: PipelineState) -> AssistantMessage:
        question = (message.content or "").strip()
        if not question:
            raise AgentError("empty user message")
        retrieval = corpus.retrieval
        state.pending_question = question
        state.calls_made += 1
        call = ToolCall(
            id=f"call_{state.calls_made}",
            name="search_passages",
            arguments={
                "query": retrieval.conversational_query(state.turns, question),
                "k": TOP_K,
                "question": question,
                "context": retrieval.filter_context(state.turns),
            },
            requestor="assistant",
        )
        return AssistantMessage(role="assistant", content=None, tool_calls=[call])

    # -- step 2 -------------------------------------------------------------------
    def _answer(self, message: ToolMessage, state: PipelineState) -> AssistantMessage:
        question = state.pending_question
        if question is None:
            raise AgentError("tool result arrived with no question pending")
        hits = _hits_from_tool_message(message)
        answer = "".join(
            corpus.rag.generate_chat_answer_stream(state.turns, question, hits, model=self.model)
        ).strip()
        if not answer:
            raise AgentError("the model returned an empty answer")
        state.turns.append({"role": "user", "content": question})
        state.turns.append({"role": "assistant", "content": answer})
        state.pending_question = None
        return AssistantMessage(role="assistant", content=answer)


def create_pipeline_agent(tools: list[Tool], domain_policy: str, **kwargs) -> JnanaPipelineAgent:
    return JnanaPipelineAgent(tools=tools, domain_policy=domain_policy, llm=kwargs.get("llm"))
