"""Settings and the made-up people who can sign in. Secrets come from the environment only."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
SAMPLES = ROOT / "samples"
GUIDE_FILE = ROOT / "guide" / "appetite-guide.md"
GUIDE_VERSION = "1.0"

load_dotenv(ROOT / ".env")  # for running on your own machine. A host sets these itself.

DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://localhost/tarnfield")
MODEL = os.environ.get("MODEL", "claude-opus-5-6")
MAX_MODEL_CALLS_PER_DAY = int(os.environ.get("MAX_MODEL_CALLS_PER_DAY", "120"))
PASSCODE = os.environ.get("DEMO_PASSCODE", "")
SESSION_SECRET = os.environ.get("SESSION_SECRET", "")
SECURE_COOKIES = os.environ.get("SECURE_COOKIES", "1") == "1"

# An underwriter may decide up to this total insured value (guide rule 4).
UNDERWRITER_LIMIT = 25_000_000

PEOPLE = {
    "asha": {"name": "Asha Menon", "role": "assistant", "title": "Underwriting assistant"},
    "paul": {"name": "Paul Renner", "role": "underwriter", "title": "Underwriter"},
    "lena": {"name": "Lena Ortiz", "role": "underwriter", "title": "Underwriter"},
    "grace": {"name": "Grace Holloway", "role": "senior", "title": "Senior underwriter"},
    "sam": {"name": "Sam Idris", "role": "senior", "title": "Senior underwriter"},
    "ruth": {"name": "Ruth Calder", "role": "audit", "title": "Internal audit"},
}
