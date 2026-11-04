"""A user that says what a test tells it to say. Replaces the LLM user simulator offline."""

from __future__ import annotations

from tau2.data_model.message import UserMessage
from tau2.user.user_simulator_base import STOP, HalfDuplexUser, UserState


class ScriptedUser(HalfDuplexUser[UserState]):
    SCRIPT: list[str] = []

    def __init__(self, tools=None, instructions=None, **_ignored):
        super().__init__(instructions=instructions, tools=tools)

    def get_init_state(self, message_history=None) -> UserState:
        return UserState(system_messages=[], messages=list(message_history or []))

    def generate_next_message(self, message, state: UserState):
        said = sum(isinstance(m, UserMessage) for m in state.messages)
        state.messages.append(message)
        text = type(self).SCRIPT[said] if said < len(type(self).SCRIPT) else STOP
        reply = UserMessage(role="user", content=text)
        state.messages.append(reply)
        return reply, state
