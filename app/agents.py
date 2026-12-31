"""The two agents. Each makes one call to the model and returns a checked shape.

Neither has any tools. They can't decide, send, save or open anything. They return a list, and the app does the rest.
"""
import hashlib

import openai
from pydantic import ValidationError

from . import db
from .checks import Facts, show
from .config import GUIDE_FILE, MAX_MODEL_CALLS_PER_DAY, MODEL, MODEL_KEY, MODEL_URL, ROOT
from .files import Document
from .models import CallInfo, Reading, Review


class AgentProblem(Exception):
    """Something a person should see on the page, in words they can act on."""


def _prompt(name: str) -> tuple[str, str]:
    """The prompt and its version. The version is a fingerprint, so it changes whenever the words do."""
    text = (ROOT / "app" / "prompts" / f"{name}.md").read_text()
    return text, f"{name}-{hashlib.sha256(text.encode()).hexdigest()[:8]}"


def _ask(agent: str, prompt_name: str, content: str, shape):
    if not MODEL_KEY:
        raise AgentProblem("No model key is set, so the agents can't run. Add MODEL_KEY to the settings.")
    if db.model_calls_today() >= MAX_MODEL_CALLS_PER_DAY:
        raise AgentProblem("Today's limit on agent runs has been reached. Finished submissions still open as usual.")
    prompt, version = _prompt(prompt_name)
    # A free plan allows few tokens a minute. The client waits and retries when it is told to slow down.
    client = openai.OpenAI(base_url=MODEL_URL, api_key=MODEL_KEY, timeout=120, max_retries=8)
    try:
        response = client.chat.completions.create(
            model=MODEL, max_completion_tokens=16000, reasoning_effort="medium",
            messages=[{"role": "system", "content": prompt}, {"role": "user", "content": content}],
            response_format={"type": "json_schema", "json_schema": {
                "name": shape.__name__, "strict": True, "schema": shape.model_json_schema()}},
        )
    except (openai.AuthenticationError, openai.PermissionDeniedError):
        raise AgentProblem("The model key was refused. Check MODEL_KEY.")
    except openai.RateLimitError:
        raise AgentProblem("The model provider's limit has been reached. Try again in a few minutes.")
    except openai.APIStatusError as error:
        raise AgentProblem(f"The model provider returned an error ({error.status_code}). Try again.")
    except openai.APITimeoutError:
        db.count_model_call(agent, MODEL, 0, 0)  # the provider may have done the work. The tokens aren't known.
        raise AgentProblem("The model provider took too long. Try again.")
    except openai.APIConnectionError:
        raise AgentProblem("The model provider couldn't be reached. Try again.")
    if not response.choices or not response.usage:  # OpenRouter can report a host's failure this way
        db.count_model_call(agent, MODEL, 0, 0)
        raise AgentProblem("The model provider returned no answer. Try again.")
    used = response.usage
    db.count_model_call(agent, response.model, used.prompt_tokens, used.completion_tokens)
    try:
        answer = shape.model_validate_json(response.choices[0].message.content or "")
    except ValidationError:
        raise AgentProblem(f"The {agent.lower()}'s answer was cut off or incomplete. Try again, or handle this file by hand.")
    return answer, CallInfo(agent=agent, model=response.model, prompt_version=version,
                            input_tokens=used.prompt_tokens, output_tokens=used.completion_tokens)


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
