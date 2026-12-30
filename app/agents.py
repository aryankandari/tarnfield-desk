"""The two agents. Each makes one call to the model and returns a checked shape.

Neither has any tools. They can't decide, send, save or open anything. They return a list, and the app does the rest.
"""
import hashlib

import anthropic
from pydantic import ValidationError

from . import db
from .checks import Facts, show
from .config import GUIDE_FILE, MAX_MODEL_CALLS_PER_DAY, MODEL, ROOT
from .files import Document
from .models import CallInfo, Reading, Review


class AgentProblem(Exception):
    """Something a person should see on the page, in words they can act on."""


def _prompt(name: str) -> tuple[str, str]:
    """The prompt and its version. The version is a fingerprint, so it changes whenever the words do."""
    text = (ROOT / "app" / "prompts" / f"{name}.md").read_text()
    return text, f"{name}-{hashlib.sha256(text.encode()).hexdigest()[:8]}"


def _ask(agent: str, prompt_name: str, content: str, shape):
    if db.model_calls_today() >= MAX_MODEL_CALLS_PER_DAY:
        raise AgentProblem("Today's limit on agent runs has been reached. Finished submissions still open as usual.")
    prompt, version = _prompt(prompt_name)
    try:
        response = anthropic.Anthropic(timeout=180).messages.parse(
            model=MODEL, max_tokens=16000, system=prompt,
            output_config={"effort": "medium"},
            messages=[{"role": "user", "content": content}],
            output_format=shape,
        )
    except ValidationError:
        db.count_model_call(agent, MODEL, 0, 0)  # it was still a paid call. The tokens aren't known here.
        raise AgentProblem(f"The {agent.lower()}'s answer was cut off. Try again.")
    except anthropic.AuthenticationError:
        raise AgentProblem("The model key is missing or was refused. Check ANTHROPIC_API_KEY.")
    except anthropic.RateLimitError:
        raise AgentProblem("The model provider is limiting requests. Try again in a minute.")
    except anthropic.APIStatusError as error:
        raise AgentProblem(f"The model provider returned an error ({error.status_code}). Try again.")
    except anthropic.APITimeoutError:
        db.count_model_call(agent, MODEL, 0, 0)  # the provider may have done the work and charged for it
        raise AgentProblem("The model provider took too long. Try again.")
    except anthropic.APIConnectionError:
        raise AgentProblem("The model provider couldn't be reached. Try again.")
    db.count_model_call(agent, response.model, response.usage.input_tokens, response.usage.output_tokens)
    if response.stop_reason != "end_turn" or response.parsed_output is None:
        raise AgentProblem(f"The {agent.lower()} gave no usable answer ({response.stop_reason}). Try again, or handle this file by hand.")
    return response.parsed_output, CallInfo(
        agent=agent, model=response.model, prompt_version=version,
        input_tokens=response.usage.input_tokens, output_tokens=response.usage.output_tokens)


def read_submission(documents: list[Document]) -> tuple[Reading, CallInfo]:
    """Reader agent: broker files in, facts with sources out."""
    parts = []
    for document in documents:
        body = "\n".join(f"[{label}] {text}" for label, text in document.pieces.items())
        parts.append(f'<file name="{document.name}">\n{body}\n</file>')
    return _ask("Reader agent", "reader", "\n\n".join(parts), Reading)


def review_submission(facts: Facts) -> tuple[Review, CallInfo]:
    """Review agent: confirmed facts and the guide in, an opinion out.

    It never sees the broker's files, so words planted in a covering note can't reach it as a letter would.
    It also isn't told the code's rule results, so the two can be compared.
    """
    lines = [f"{key}: {show(key.split('#')[0], facts.get(key))}" for key in facts.mentions if facts.get(key)]
    paid = facts.recent_claims() or []
    figures = [
        f"Insured values added up: ${facts.locations_sum():,}",
        f"Claims in the last five years: {len(paid)}, with ${sum(paid):,} paid in total",
        f"Days from received to start: {facts.days_to_start()}",
    ]
    content = (f"<guide>\n{GUIDE_FILE.read_text()}\n</guide>\n\n<facts>\n" + "\n".join(lines) +
               "\n</facts>\n\n<figures>\n" + "\n".join(figures) + "\n</figures>")
    return _ask("Review agent", "review", content, Review)
