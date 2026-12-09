"""Project settings (SPEC 2.4) with the Demo 0 profile (spec/tasks/02_DEMO0_BUILD.md section 4).

ALL DATA ARE SYNTHETIC - FOR DEMO PURPOSES ONLY.
Values marked `# TBD` are SPEC defaults the team has not decided yet (listed in spec/OPEN_ITEMS.md).
Values marked `# DEMO PROFILE` override SPEC because dataset v3.4 differs from what SPEC assumed.
"""

from __future__ import annotations

import os
from datetime import date
from decimal import Decimal
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent  # backend/
REPO = ROOT.parent
load_dotenv(REPO / ".env")

# --- paths -----------------------------------------------------------------
DATA_DIR = REPO / "data"  # git-ignored except its README
DATASET_DIR = DATA_DIR / "raw"  # raw v3.4; never read data/raw/dev/
CLEANED_DIR = DATA_DIR / "cleaned"
# DB_DIR=data/demo runs the app on the presentation copy that scripts/build_demo_db.py builds; unset: data/
DB_DIR = REPO / os.environ["DB_DIR"] if os.getenv("DB_DIR") else DATA_DIR
APP_DB = DB_DIR / "app.db"
AGENT_DB = DB_DIR / "agent.db"  # SPEC v1.7 3.4, built by pipeline/build_agent_db.py
SQL_TOOL_PATH = Path(__file__).resolve().parent / "tools" / "sql_tool.py"  # sql_sandbox on tools/sandbox.py
PROMPTS_DIR = REPO / "spec" / "prompts"  # team-edited, kept with the other specs
WORD_LISTS_DIR = REPO / "spec" / "word_lists"  # team-owned guard lists

# --- time (SPEC 2.3) -------------------------------------------------------
DEMO_MODE = True
# Unset: the computer's date. DEMO_TODAY=2026-10-14 in .env fixes the date for a rehearsal; the tests fix it this way.
DEMO_TODAY = date.fromisoformat(os.environ["DEMO_TODAY"]) if os.getenv("DEMO_TODAY") else None
DEMO_MANAGER = "Demo Manager"  # DEMO PROFILE / TBD: dataset has manager_id only, no names

# --- privacy & thresholds --------------------------------------------------
MIN_N = 4  # compared with RESPONDENTS (team decision 2026-10-22, OPEN_ITEMS #30; SPEC v1.7 2.4 says team size). Gallup source [TBC]
MAX_CHARTS = 3  # team decision 2026-10-20: Survey overview shows at most 3 charts at once
LINE_MAX_ITEMS = 5  # team decision 2026-10-19: a line chart compares at most 5 items; more items use the heatmap
MIN_N_DISTRIBUTION: int | None = None  # TBD: response distribution hidden while None
DECLINE_THRESHOLD = Decimal("-0.15")
PERCENTILE_BANDS = ((75, "High"), (50, "Middle"), (0, "Low"))  # TBD: project-defined, not Gallup
MANAGER_SHARE_FLAG = Decimal("0.5")
COMMITMENTS_MIN, COMMITMENTS_MAX = 3, 4
REVIEW_DEFAULT_DAYS = 30  # TBD
KPI_CONVERSATION_DAYS = 30  # TBD
KIT_MINUTES_OPTIONS = (20, 30, 45, 60)  # SPEC v1.7 2.4
KIT_DEFAULT_MINUTES = 30
INVITE_LENGTH_OPTIONS = KIT_MINUTES_OPTIONS  # the kit's lengths: an invitation never sets a length no kit has (ENV-04, OPEN_ITEMS #70)
FORM_MIN_N = 4  # SPEC 2.4: show nothing from the pre-meeting form below this many responses
MAX_ACTIVE_CYCLES = 3  # SPEC 15.1: active cycles per team; the UI recommends one at a time
MAX_FOCUS_ITEMS = 3  # SPEC v1.7 2.4: focus items chosen in the meeting (recommended 1)
NOTES_UPLOAD_MAX_BYTES = 2 * 1024 * 1024  # SPEC v1.7 2.4
MAX_GUARD_RETRIES = 1
# TBD: when the Metrics page raises an alert about the AI, over the last 24 hours (OPEN_ITEMS #110)
MONITOR_MIN_CALLS, MONITOR_DOWN_CALLS, MONITOR_BAD_RATINGS = 5, 3, 2
MONITOR_FAILED_SHARE, MONITOR_CAUGHT_SHARE, MONITOR_SLOW_MS = Decimal("0.2"), Decimal("0.3"), 30_000
RELIANCE_EDITED_RATIO = 0.6  # TBD: how alike a confirmed text must be to count as the AI's, edited (OPEN_ITEMS #110)
CHAT_HISTORY_TURNS = 4  # SPEC v1.7 2.4
CHAT_MAX_TOOL_CALLS = 3  # SPEC v1.7 2.4 (task 04)
ATTENTION_SOON_DAYS, ATTENTION_IDLE_DAYS = 7, 7  # TBD: what Home calls soon, and when a cycle counts as left (OPEN_ITEMS #106)
CHAT_MAX_CHARS = 1000  # TBD: the longest chat message (OPEN_ITEMS #103)
SQL_MAX_ROWS, SQL_TIMEOUT_S = 100, 1  # SPEC v1.7 8.3 (task 04)
CHAT_LIMIT_PER_MANAGER_HOUR = 15  # [TBC] SPEC v1.7 2.4
CHAT_LIMIT_PER_TEAM_DAY = 60  # [TBC] SPEC v1.7 2.4
RAG_K_CARD, RAG_K_KIT_ITEM, RAG_K_KIT_AGENDA = 3, 3, 2  # SPEC v1.7 2.4
RAG_K_CHAT = 3  # SPEC v1.7 2.4

# --- Q12 items -------------------------------------------------------------
# Item TEXT is Gallup proprietary: it is loaded from data/raw/ into app.db by
# pipeline/build_app_db.py and never hard-coded in source (the repo may be public).
ITEM_IDS = ("Q00",) + tuple(f"Q{i:02d}" for i in range(1, 13))
Q12_IDS = ITEM_IDS[1:]
FOUNDATIONAL = tuple(f"Q{i:02d}" for i in range(1, 7))
MANAGER_DRIVEN = ("Q04", "Q05", "Q06", "Q11")
LEVELS = {
    "basic": ("Basic Needs", "What do I get?", ("Q01", "Q02")),
    "individual": ("Individual Contribution", "What do I give?", ("Q03", "Q04", "Q05", "Q06")),
    "teamwork": ("Teamwork", "Do I belong?", ("Q07", "Q08", "Q09", "Q10")),
    "growth": ("Growth", "How do I grow?", ("Q11", "Q12")),
}

# --- business KPIs (SPEC v1.7 2.2: eight annual metrics from business_outcomes.csv, dataset v3.5)
# Ids, labels and formats follow the dataset's kpi_definitions.csv (the dataset wins over SPEC: SPEC's
# `profitability_margin` is the dataset's `gross_margin_rate`, spec/OPEN_ITEMS.md #29). Definitions are [TBC].
# A metric that does not apply to a team has no value (NULL), never 0.
KPIS = {
    # metric_id: (label, better, display)  display: "pct1" = x100, 1 dp, "%"; "dec1" = 1 dp; "dec2" = 2 dp
    "turnover_rate": ("Turnover rate", "lower", "pct1"),
    "absenteeism_rate": ("Absenteeism rate", "lower", "pct1"),
    "customer_experience_score": ("Customer experience score", "higher", "dec1"),
    "quality_score": ("Quality score", "higher", "dec1"),
    "productivity_rate": ("Productivity", "higher", "pct1"),
    "safety_incident_rate": ("Safety incidents", "lower", "dec2"),
    "gross_margin_rate": ("Profitability", "higher", "pct1"),
    "shrinkage_rate": ("Shrinkage", "lower", "pct1"),
}

# --- LLM (instructor's access guide; overrides SPEC 10 where they differ) ---
def _env(name: str, default: str) -> str:
    """Empty values in .env fall back to the default."""
    return os.getenv(name) or default


APP_URL = _env("APP_URL", "http://localhost:3000").rstrip("/")  # where the calendar files' links open the app
AZURE_OPENAI_RESOURCE = _env("AZURE_OPENAI_RESOURCE", "gw-sb-07")  # Group 7 only
AZURE_OPENAI_ENDPOINT = _env("AZURE_OPENAI_ENDPOINT", f"https://{AZURE_OPENAI_RESOURCE}.openai.azure.com/")
AZURE_OPENAI_API_VERSION = _env("AZURE_OPENAI_API_VERSION", "2025-03-01-preview")
# TBD: start with the flagship to judge quality, then try gpt-5.4-mini
AZURE_OPENAI_DEPLOYMENT_CHAT = _env("AZURE_OPENAI_DEPLOYMENT_CHAT", "gpt-5.4")
AZURE_OPENAI_DEPLOYMENT_EMBED = _env("AZURE_OPENAI_DEPLOYMENT_EMBED", "text-embedding-3-small")  # on gw-sb-07, checked 2026-11-16
MAX_OUTPUT_TOKENS = 1600  # instructor's guide: do not lower
# Answers that need more room, by output schema (never lower than MAX_OUTPUT_TOKENS). The meeting kit is the longest
# answer and is likely cut off near 1600 (INVALID_OUTPUT on two computers, 2026-12-09; spec/OPEN_ITEMS.md #4).
MAX_OUTPUT_TOKENS_BY_SCHEMA = {"Kit": 2400}


def max_output_tokens(schema_name: str) -> int:
    return max(MAX_OUTPUT_TOKENS, MAX_OUTPUT_TOKENS_BY_SCHEMA.get(schema_name, 0))


# SPEC 10 says "minimal", which gpt-5.4 rejects; "low" is the closest it accepts. With "medium" the model spent the 1600
# output tokens on reasoning and Organize notes came back cut off (live test 2026-10-27, spec/OPEN_ITEMS.md #4).
REASONING_EFFORT = _env("REASONING_EFFORT", "low")
# Evaluation v5.1, 3.2: "multi" = each agent mode loads its own prompt (the app, method C-multi); "baseline-1" = one
# prompt with the shared rules and every mode of all four agents, merged unchanged (method C-single). Evaluation only.
PROMPT_SET = _env("PROMPT_SET", "multi")
# Sign-in (judges' feedback, 2026-11-16): a manager sees only their own teams. Demo accounts, no passwords; the session
# cookie is signed with SESSION_SECRET (from the environment, else data/session_secret, made once and git-ignored).
REQUIRE_LOGIN = _env("REQUIRE_LOGIN", "1") != "0"


def _session_secret() -> str:
    """From the environment, else kept in data/session_secret (git-ignored), made once, so a restart signs no one out."""
    if _env("SESSION_SECRET", ""):
        return _env("SESSION_SECRET", "")
    path = DATA_DIR / "session_secret"
    try:
        if path.exists() and path.read_text().strip():
            return path.read_text().strip()
        import os
        import secrets
        value = secrets.token_hex(32)
        path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)  # readable by this user only
        with os.fdopen(fd, "w") as f:
            f.write(value)
        return value
    except OSError:  # a read-only folder: a new one at each start, as before
        return __import__("secrets").token_hex(32)


SESSION_SECRET = _session_secret()
SESSION_DAYS = 14  # TBD: how long a sign-in lasts on one browser; Sign out ends it at once (OPEN_ITEMS #106)
# "azure" = call GW Azure OpenAI; "fake" = canned FakeLLM (no network, used by tests)
LLM_MODE = _env("LLM_MODE", "azure")
# SPEC 2.4: a random string generated at each back-end start-up (or set in .env); never logged or stored. One value
# for every prompt and every output check.
CANARY = _env("CANARY", "") or "cnry-" + __import__("secrets").token_hex(8)


def endpoint_is_ours(url: str | None = None) -> bool:
    """SPEC 10, 13.3 #27: only Group 7's resource. The full hostname is checked (not just a prefix), so
    "gw-sb-07.<another domain>" or another group's resource is refused."""
    from urllib.parse import urlparse

    host = urlparse(url if url is not None else AZURE_OPENAI_ENDPOINT).hostname or ""
    return host == "gw-sb-07.openai.azure.com"


def api_key() -> str | None:
    """The key is read from the environment only; never logged or returned to a client.
    The instructor's name first, SPEC 10's name as a fallback (build manual item 08)."""
    return os.getenv("GW_AZURE_OPENAI_KEY") or os.getenv("AZURE_OPENAI_API_KEY") or None
