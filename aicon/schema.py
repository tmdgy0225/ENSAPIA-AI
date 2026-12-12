"""데모 출력 스키마 (AI 사수에게 보고한 스키마와 같다)."""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field

Verdict = Literal["보상", "거절", "추가확인"]


class Evidence(BaseModel):
    log: str                      # payment / grant / item / inventory / compensation / login / inquiry
    id: Optional[str] = None
    field: str
    value: str
    rule: Optional[str] = None


class Compensation(BaseModel):
    item_id: str
    item_name: str
    quantity: int
    amount: int


class TraceStep(BaseModel):
    kind: Literal["tool", "llm", "harness", "rule", "rag"]
    name: str
    detail: str
    ms: int = 0


class AIOpinion(BaseModel):
    """조사 단계에서 AI(또는 오프라인 대체 에이전트)가 제출한 결과."""
    inquiry_summary: str
    claimed_purchase_count: int = 0
    unverified_claims: list[str] = Field(default_factory=list)
    proposed_verdict: Optional[Verdict] = None
    proposed_rules: list[str] = Field(default_factory=list)
    reasoning: str = ""
    confidence: float = 0.0
    reply_draft: str = ""


class AgentResult(BaseModel):
    inquiry_id: str
    verdict: Verdict
    matched_rules: list[str]
    primary_rule: str
    base_verdict: Optional[Verdict] = None   # 추가확인일 때 규칙상 원래 판정(보조 의견)
    hold_reason: Optional[str] = None
    evidence: list[Evidence]
    confidence: float
    compensation: Optional[Compensation] = None
    ignored_claims: list[str] = Field(default_factory=list)
    policy_refs: list[dict] = Field(default_factory=list)
    similar_cases: list[dict] = Field(default_factory=list)
    reply_draft: str
    ai_opinion: Optional[AIOpinion] = None
    mode: str
    agent_ms: int
    trace: list[TraceStep] = Field(default_factory=list)
    operator_action: Literal["대기", "승인", "수정 후 승인", "반려"] = "대기"
