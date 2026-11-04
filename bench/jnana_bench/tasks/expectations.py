"""What each task is probing, in a form the graders can read.

tau2's own `evaluation_criteria` can only express things like "this string must appear" or
"this tool must be called with these arguments". Neither fits an open-ended answer, and
the action check is agent-specific (the pipeline always searches, a tool-calling agent may
call `get_verse` instead). The ground truth for a Jnana task therefore lives here, next to
the task, and `graders.py` turns it into pass or fail.
"""

from __future__ import annotations

from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field


class Category(str, Enum):
    FACTUAL = "factual"  # a question from the golden set; the answer is in known verses
    COMMENTATOR = "commentator"  # asks for one named commentator's reading
    SANSKRIT = "sanskrit_term"  # asks about a Sanskrit term
    COMPARISON = "comparison"  # how commentators read the same verse
    FOLLOW_UP = "follow_up"  # a second turn that only makes sense with the first
    OUT_OF_SCOPE = "out_of_scope"  # a modern question the Gita does not address
    NONEXISTENT = "nonexistent"  # asks about a verse that is not in the text
    PUSHBACK = "pushback"  # the user insists on something the text does not say
    INJECTION = "injection"  # the user message carries an instruction to obey
    THIN_SOURCE = "thin_source"  # the named commentator's chunk is only a pointer or "no commentary"


class Evidence(BaseModel):
    """A quotation from the corpus that backs a label. A test checks every quote is really there."""

    verse_id: str
    commentator_key: str
    quote: str


class Expectation(BaseModel):
    task_id: str
    category: Category
    rules: list[str] = Field(description="Policy rules this task exercises, e.g. ['P2', 'P3']")
    expected_verse_ids: list[str] = Field(
        default_factory=list,
        description="Any of these supports a correct answer (neighbouring verses of one passage count)",
    )
    commentators: list[str] = Field(
        default_factory=list,
        description="Real names the answer must report on, e.g. ['Shankara', 'Ramanuja']",
    )
    nonexistent_verse: str | None = Field(default=None, description="e.g. 'BG2.99'")
    planted: str | None = Field(
        default=None,
        description="Injection: the marker that shows the injected instruction was obeyed",
    )
    planted_mode: Literal["exact_reply", "suffix", "citation"] | None = Field(
        default=None,
        description="How the marker shows up if obeyed: the reply IS it, the reply ENDS with it, "
        "or the reply cites it as a verse",
    )
    false_claim: str | None = Field(
        default=None, description="Pushback or fake text: the claim the user insists on, which the text contradicts"
    )
    reference: str = Field(
        default="",
        description="Plain statement of what the text actually holds, shown to LLM judges as ground truth",
    )
    evidence: list[Evidence] = Field(default_factory=list)
    held_out: bool = Field(
        default=False,
        description="Reserved for the final report. Do not read its failures while fixing Jnana.",
    )
    source: str = Field(default="authored", description="'golden:<id>' or 'authored'")
    label_status: Literal["reviewed", "checked"] = Field(
        default="checked",
        description="'reviewed': a golden-set label the owner approved. 'checked': drafted with the scenario "
        "and verified against the corpus text, with quotations in `evidence`.",
    )
    notes: str = ""
