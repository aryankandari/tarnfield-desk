"""Settings and the made-up people who can sign in. Secrets come from the environment only."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
SAMPLES = ROOT / "samples"
GUIDE_FILE = ROOT / "guide" / "appetite-guide.md"
GUIDE_VERSION = "1.1"

load_dotenv(ROOT / ".env")  # for running on your own machine. A host sets these itself.

DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://localhost/tarnfield")
# An open model. Any server that speaks the OpenAI chat format works, including one the insurer runs itself.
MODEL = os.environ.get("MODEL", "nvidia/nemotron-3.5-super-vl:free")
MODEL_URL = os.environ.get("MODEL_URL", "https://openrouter.ai/api/v1")
MODEL_KEY = os.environ.get("MODEL_KEY", "")
MAX_MODEL_CALLS_PER_DAY = int(os.environ.get("MAX_MODEL_CALLS_PER_DAY", "30"))
PASSCODE = os.environ.get("DEMO_PASSCODE", "")
SESSION_SECRET = os.environ.get("SESSION_SECRET", "")
SECURE_COOKIES = os.environ.get("SECURE_COOKIES", "1") == "1"

# The most each role may quote, by total insured value. Dana Whitfield gave these on December 30, 2026.
# Above the senior limit, the Chief Underwriting Officer decides.
UNDERWRITER_LIMIT = 10_000_000
SENIOR_LIMIT = 50_000_000

PEOPLE = {
    "asha": {"name": "Asha Menon", "role": "assistant", "title": "Underwriting assistant"},
    "paul": {"name": "Paul Renner", "role": "underwriter", "title": "Underwriter"},
    "lena": {"name": "Lena Ortiz", "role": "underwriter", "title": "Underwriter"},
    "grace": {"name": "Grace Holloway", "role": "senior", "title": "Senior underwriter"},
    "sam": {"name": "Sam Idris", "role": "senior", "title": "Senior underwriter"},
    "helen": {"name": "Helen Marsh", "role": "chief", "title": "Chief Underwriting Officer"},
    "ruth": {"name": "Ruth Calder", "role": "audit", "title": "Internal audit"},
}
