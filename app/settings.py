"""Settings. Business rules and people come from config/. Secrets come from the environment only."""
import os
import tomllib
from pathlib import Path

import yaml
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
SAMPLES = ROOT / "samples"
CONFIG = ROOT / "config"
GUIDE_FILE = CONFIG / "appetite-guide.md"
RULES = tomllib.loads((CONFIG / "rules.toml").read_text())
PROMPTS = yaml.safe_load((CONFIG / "prompts.yaml").read_text())
PEOPLE = tomllib.loads((CONFIG / "people.toml").read_text())

load_dotenv(ROOT / ".env")  # for running on your own machine. A host sets these itself.

DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://localhost/tarnfield")
# An open model. Any server that speaks the OpenAI chat format works, including one the insurer runs itself.
MODEL = os.environ.get("MODEL", "nvidia/nemotron-3.5-super-vl")
MODEL_URL = os.environ.get("MODEL_URL", "https://openrouter.ai/api/v1")
MODEL_KEY = os.environ.get("MODEL_KEY", "")
MODEL_EFFORT = os.environ.get("MODEL_EFFORT", "medium")  # how long it thinks. Empty for models without this setting.
MAX_MODEL_CALLS_PER_DAY = int(os.environ.get("MAX_MODEL_CALLS_PER_DAY", "30"))
PASSCODE = os.environ.get("DEMO_PASSCODE", "")
SESSION_SECRET = os.environ.get("SESSION_SECRET", "")
SECURE_COOKIES = os.environ.get("SECURE_COOKIES", "1") == "1"
SIGN_IN_TRIES = int(os.environ.get("SIGN_IN_TRIES", "8"))  # wrong passcodes from one address in ten minutes
FRESH_RUNS_PER_DAY = int(os.environ.get("FRESH_RUNS_PER_DAY", "10"))

# Traces go to LangSmith only when there is a key. app/agents/tracing.py limits what they hold.
os.environ["LANGSMITH_TRACING"] = "true" if os.environ.get("LANGSMITH_API_KEY") else "false"
os.environ.setdefault("LANGSMITH_PROJECT", "tarnfield-desk")
