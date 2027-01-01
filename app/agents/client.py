"""One call to the model, with a fixed answer format, a daily limit and errors a person can act on."""
import hashlib
import time

import openai
from langsmith.wrappers import wrap_openai
from pydantic import ValidationError

from ..domain import CallInfo, leftovers
from ..settings import MAX_MODEL_CALLS_PER_DAY, MODEL, MODEL_EFFORT, MODEL_KEY, MODEL_URL, PROMPTS
from ..storage import db


class AgentProblem(Exception):
    """Something a person should see on the page, in words they can act on."""


def _prompt(name: str) -> tuple[str, str]:
    """The prompt and its version. The version is a fingerprint, so it changes whenever the words do."""
    text = PROMPTS[name]
    return text, f"{name}-{hashlib.sha256(text.encode()).hexdigest()[:8]}"


# OpenRouter passes calls to many hosts. Use only those that keep to the answer format and don't store prompts.
HOSTS = {"provider": {"require_parameters": True, "data_collection": "deny"}} if "openrouter.ai" in MODEL_URL else {}


class BadFormat(Exception):
    """The model answered, but not in the format asked for."""


def ask(agent: str, prompt_name: str, content: str, shape):
    """The model's checked answer. A badly formed one is asked for once more."""
    try:
        return _ask_once(agent, prompt_name, content, shape)
    except BadFormat:
        pass
    try:
        return _ask_once(agent, prompt_name, content, shape)
    except BadFormat:
        raise AgentProblem(f"The {agent.lower()}'s answer was cut off or incomplete. Try again, or handle this file by hand.")


def _ask_once(agent: str, prompt_name: str, content: str, shape):
    if not MODEL_KEY:
        raise AgentProblem("No model key is set, so the agents can't run. Add MODEL_KEY to the settings.")
    if db.model_calls_today() >= MAX_MODEL_CALLS_PER_DAY:
        raise AgentProblem("Today's limit on agent runs has been reached. Finished submissions still open as usual.")
    left = leftovers(content)
    if left:
        raise AgentProblem(f"These files may still hold {' and '.join(left)}, so nothing was sent to the model. Handle this submission by hand.")
    prompt, version = _prompt(prompt_name)
    # A free plan allows few tokens a minute. The client waits and retries when it is told to slow down.
    client = wrap_openai(openai.OpenAI(base_url=MODEL_URL, api_key=MODEL_KEY, timeout=120, max_retries=8))
    began = time.monotonic()
    try:
        response = client.chat.completions.create(
            model=MODEL, max_completion_tokens=16000, **({"reasoning_effort": MODEL_EFFORT} if MODEL_EFFORT else {}),
            messages=[{"role": "system", "content": prompt}, {"role": "user", "content": content}],
            extra_body=HOSTS,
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
        raise BadFormat()
    return answer, CallInfo(agent=agent, model=response.model, prompt_version=version,
                            input_tokens=used.prompt_tokens, output_tokens=used.completion_tokens,
                            cost=getattr(used, "cost", None), seconds=round(time.monotonic() - began, 1))
