"""튜닝 값과 여러 모듈이 함께 쓰는 상수."""

from pathlib import Path
from zoneinfo import ZoneInfo

PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"
RULES_DIR = ".claude/rules"

MODEL = "claude-opus-5-5"
EFFORT = "high"
MAX_TURNS = 12
MAX_TOKENS = 16_000
FALLBACK_BETA = "server-side-fallback-2026-07-01"

MAX_CHANGED_LINES = 2_000
MAX_CHANGED_FILES = 50
MAX_FINDING_BODY_CHARS = 4_000
KEY_EXPIRY_WARN_DAYS = 14

# 도구 결과 한도
MAX_TOOL_OUTPUT_CHARS = 60_000
MAX_FIND_RESULTS = 100
MAX_SEARCH_RESULTS = 100
MAX_SEARCH_LINE_CHARS = 200
MAX_SEARCH_FILE_BYTES = 1_000_000

REQUIRED_CHECKS = ("build", "lint")
CHECK_NAME = "pr-review"
SUMMARY_MARKER = "<!-- pr-review-summary"
SEVERITIES = ("Critical", "High", "Medium", "Low")
INLINE_SEVERITIES = ("Critical", "High")

# Opus 5.5 단가(100만 토큰당 달러). 로그용 추정치다.
PRICE_INPUT, PRICE_OUTPUT, PRICE_CACHE_READ, PRICE_CACHE_WRITE = 4.0, 20.0, 0.2, 5.0

KST = ZoneInfo("Asia/Seoul")
EXCLUDED_FROM_SIZE = (
    "*.lock", "*.lockfile", "*/build/*", "*/generated/*",
    "*.png", "*.jpg", "*.jpeg", "*.gif", "*.webp", "*.ico", "*.ttf", "*.otf",
)
