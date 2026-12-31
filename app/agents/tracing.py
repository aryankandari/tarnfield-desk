"""What LangSmith may see: each model call exactly as the model saw it, with placeholders for personal details.

Every other step holds the real words, so only its name, time and result (worked or failed) are sent.
"""
import os
import re

import langsmith


def only_what_the_model_saw(data: dict) -> dict:
    """LangSmith passes the inputs, outputs and error of every step through here before sending them."""
    if "messages" in data or "choices" in data:
        return data
    if "error" in data:  # the kind of error, without its message, which could quote a file
        return {"error": (re.match(r"\w+", str(data["error"])) or ["Error"])[0]}
    return {}


def set_up():
    if os.environ.get("LANGSMITH_API_KEY"):
        langsmith.configure(client=langsmith.Client(anonymizer=only_what_the_model_saw))
