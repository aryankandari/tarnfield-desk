"""The two agents. Each makes one call to the model and returns a checked shape.

Neither has any tools. They can't decide, send, save or open anything.
"""
from . import tracing
from .client import AgentProblem
from .reader import read_submission
from .reviewer import review_submission

tracing.set_up()
