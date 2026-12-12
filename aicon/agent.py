"""하네스: 조사(AI) → 규칙 판정 → 안전장치(H1~H3) → 결과물 조립.

입력 → 정보 확인 → 판단 → 결과물 → 사람 검수 흐름 중
'사람 검수' 직전까지를 담당한다. 지급은 app.py 승인 버튼에서만 일어난다.
"""
from __future__ import annotations

import time

from . import rag, rules
from .config import CONFIDENCE_THRESHOLD, default_mode
from .investigators import ClaudeInvestigator, InvestigationError, OfflineInvestigator
from .reply import template_reply
from .schema import AgentResult, AIOpinion, TraceStep
from .store import Store, load_store
from .tools import ToolExecutor


def make_investigator(mode: str | None = None):
    mode = mode or default_mode()
    return ClaudeInvestigator() if mode == "claude" else OfflineInvestigator()


def process(inquiry_id: str, investigator=None, store: Store | None = None,
            inquiry: dict | None = None) -> AgentResult:
    """inquiry 를 넘기면 저장된 문의 대신 그 문의를 처리한다(화면에서 직접 입력한 문의)."""
    store = store or load_store()
    investigator = investigator or make_investigator()
    inquiry = inquiry or store.inquiry(inquiry_id)
    trace: list[TraceStep] = []
    t0 = time.perf_counter()

    # 1) 정보 확인: AI가 도구로 로그를 조회하고 문의를 해석
    executor = ToolExecutor(store, inquiry, trace)
    opinion: AIOpinion | None = None
    failure = None
    try:
        opinion = investigator.investigate(store, inquiry, executor, trace)
    except InvestigationError as e:
        failure = str(e)
        trace.append(TraceStep(kind="harness", name="H3 조사 미완료", detail=failure))

    # 2) 판단: 결정적 규칙 엔진 (AI 결과와 무관하게 항상 실제 로그로 다시 계산)
    claimed = opinion.claimed_purchase_count if opinion else 0
    outcome = rules.evaluate(store, inquiry["user_id"], inquiry["item_id"], claimed)
    trace.append(TraceStep(kind="rule", name="규칙 엔진",
                           detail=f"해당 규칙 {outcome.matched_rules or '없음'} → {outcome.verdict} ({outcome.primary_rule})"))

    verdict, primary, base, hold = outcome.verdict, outcome.primary_rule, outcome.base_verdict, outcome.hold_reason
    matched = list(outcome.matched_rules)

    def force_hold(rule: str, reason: str) -> None:
        nonlocal verdict, primary, base, hold
        if verdict != "추가확인":
            base = verdict
        verdict, primary = "추가확인", rule
        hold = reason if not hold else f"{reason} / {hold}"
        matched.insert(0, rule)
        trace.append(TraceStep(kind="harness", name=f"{rule} 안전장치", detail=reason))

    # 3) 안전장치
    if failure:
        force_hold("H3", f"AI 조사 미완료: {failure}")
    else:
        if opinion.confidence < CONFIDENCE_THRESHOLD:
            force_hold("H1", f"AI 확신도 {opinion.confidence:.2f} < {CONFIDENCE_THRESHOLD}")
        if opinion.proposed_verdict and opinion.proposed_verdict != outcome.verdict:
            force_hold("H2", f"AI 제안({opinion.proposed_verdict})과 규칙 판정({outcome.verdict})이 다름")

    # 4) 결과물: 정책 근거(RAG), 유사 사례, 답변 초안
    rule_ids = [r for r in matched if r[0] in "RH"]
    policy_refs = [p for p in (rag.policy_section(r) for r in dict.fromkeys(rule_ids)) if p]
    case_query = " ".join(outcome.matched_rules) + " " + (opinion.inquiry_summary if opinion else inquiry["text"])
    similar = rag.search_cases(case_query, k=2)
    trace.append(TraceStep(kind="rag", name="정책·사례 검색",
                           detail=f"조항 {[p['section'] for p in policy_refs]}, 유사 사례 {[c['case_id'] for c in similar]}"))

    use_ai_reply = opinion and opinion.reply_draft and opinion.proposed_verdict == verdict
    reply = opinion.reply_draft if use_ai_reply else template_reply(
        store, inquiry, verdict, primary, outcome.compensation)

    confidence = opinion.confidence if opinion else 0.0
    return AgentResult(
        inquiry_id=inquiry_id, verdict=verdict, matched_rules=matched, primary_rule=primary,
        base_verdict=base, hold_reason=hold, evidence=outcome.evidence, confidence=confidence,
        compensation=outcome.compensation, ignored_claims=opinion.unverified_claims if opinion else [],
        policy_refs=policy_refs, similar_cases=similar, reply_draft=reply, ai_opinion=opinion,
        mode=investigator.mode, agent_ms=int((time.perf_counter() - t0) * 1000), trace=trace,
    )
