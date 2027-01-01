"""What the desk knows about insurance: facts, checks, rules and authority. No web, database or LLM."""
from .authority import NotAllowed, check_assistant, check_decision, check_feedback, higher_authority, why_no_quote
from .email import broker_email
from .facts import Facts, find_gaps
from .guardrails import defang, find_planted
from .models import CallInfo, Document, Fact, FlaggedText, ReadFact, Reading, Review, RuleOpinion
from .pii import Hider, leftovers, name_finder
from .quality import PROBLEMS, summarise
from .quotes import find_quote, quote_supports, verify
from .rules import apply_rules, combine, suggest
from .values import LABELS, PER_CLAIM, PER_LOCATION, WHOLE, parse, show
