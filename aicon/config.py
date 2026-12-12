"""정책 상수와 실행 설정."""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
RUNTIME_DIR = DATA_DIR / "runtime"
POLICY_PATH = ROOT / "docs" / "policy.md"

# ---- 정책 값 (docs/policy.md 와 같아야 한다) ----
COMP_AMOUNT_LIMIT = 50_000          # R6: 보상 예정 금액 한도(원)
DUPLICATE_WINDOW_DAYS = 30          # R6: 같은 아이템 재보상 확인 기간
SUSPICIOUS_LOGIN_WINDOW_HOURS = 24  # R7: 삭제·거래 직전 확인 구간
DEVICE_HISTORY_DAYS = 30            # R7: "평소 기기" 판단에 쓰는 과거 접속 기간
CONFIDENCE_THRESHOLD = 0.7          # H1
SYSTEM_ERROR_CODES = {"MAINT_ROLLBACK", "SERVER_ERROR", "DB_SYNC_FAIL"}  # R2
BASELINE_MINUTES = 10               # 사람이 직접 처리할 때 건당 추정 시간

# ---- 실행 설정 ----
MODEL = os.getenv("AICON_MODEL", "claude-sonnet-5-5")
EFFORT = os.getenv("AICON_EFFORT", "medium")
MAX_AGENT_TURNS = int(os.getenv("AICON_MAX_TURNS", "8"))
# 서버 측 거부(refusal) 대체 모델 사용 여부. 주최 측 프록시가 베타 기능을 막으면 0으로 끈다.
USE_FALLBACKS = os.getenv("AICON_FALLBACKS", "1") == "1"


def default_mode() -> str:
    """claude: Claude API 사용 / offline: API 없이 규칙 기반 대체 에이전트 사용."""
    forced = os.getenv("AICON_MODE")
    if forced in ("claude", "offline"):
        return forced
    if os.getenv("ANTHROPIC_API_KEY") or os.getenv("ANTHROPIC_AUTH_TOKEN"):
        return "claude"
    return "offline"
