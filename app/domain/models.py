"""The shapes that move between the agents, the checks and the screens."""
from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

FactName = Literal[
    "insured_name", "broker", "business_type", "cover_requested",
    "received_date", "start_date", "stated_total", "no_claims",
    "place", "insured_value", "year_built", "sprinklers",
    "claim_date", "claim_cause", "claim_paid",
]


@dataclass
class Document:
    """One broker file, split into labelled pieces of text."""
    name: str
    sha256: str
    pieces: dict[str, str]  # label -> text


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


# ---- What the reader agent returns ----

class ReadFact(Strict):
    """One fact with its evidence. Every field is required, so a fact can't arrive without a source."""
    fact: FactName
    item: int = Field(description="0 for a fact about the whole submission. For a location or a claim, its number, starting at 1.")
    value: str
    file: str
    where: str = Field(description="The label in square brackets before the text, such as 'page 1' or 'Locations!B2'.")
    quote: str = Field(description="The exact words in the file, copied character for character.")


class FlaggedText(Strict):
    file: str
    where: str
    quote: str


class Reading(Strict):
    facts: list[ReadFact]
    flagged_text: list[FlaggedText]


# ---- What the review agent returns ----

class RuleOpinion(Strict):
    rule: int
    result: Literal["met", "not met", "unclear"]
    reason: str
    facts: list[str] = Field(description="Keys of the facts this rests on, such as 'stated_total' or 'year_built#2'.")


class Review(Strict):
    rules: list[RuleOpinion]
    suggestion: Literal["quote", "decline", "refer"]
    reasons: list[str]
    look_at: list[str]


# ---- What the app keeps ----

class Fact(BaseModel):
    fact: FactName
    item: int = 0
    value: str
    file: str
    where: str = ""
    quote: str = ""
    by: str = "Reader agent"

    @property
    def key(self) -> str:
        return f"{self.fact}#{self.item}" if self.item else self.fact


class CallInfo(BaseModel):
    """Which model and prompt produced an answer. Goes on the record."""
    agent: str
    model: str
    prompt_version: str
    input_tokens: int = 0
    output_tokens: int = 0
    cost: float | None = None     # in dollars, when the provider says
    seconds: float = 0
    hidden: dict[str, int] = {}   # how many personal details were hidden from the model, by kind
