"""보상 정책 R1~R7 규칙 엔진.

판정은 LLM이 아니라 이 결정적(deterministic) 코드가 내린다.
같은 로그에는 항상 같은 판정이 나오므로 평가셋으로 품질을 검증할 수 있다.
적용 순서: 추가확인(R6, R7) → 거절(R3, R4, R5) → 보상(R1, R2)
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import timedelta
from typing import Optional

from .config import (COMP_AMOUNT_LIMIT, DEVICE_HISTORY_DAYS, DUPLICATE_WINDOW_DAYS,
                     SUSPICIOUS_LOGIN_WINDOW_HOURS, SYSTEM_ERROR_CODES)
from .schema import Compensation, Evidence
from .store import Store, parse_ts

HOLD_RULES = ("R6", "R7")
REJECT_RULES = ("R3", "R4", "R5")
COMP_RULES = ("R1", "R2")
REMOVAL_ACTIONS = {"use", "delete", "trade", "expire"}


@dataclass
class Match:
    rule: str
    reason: str


@dataclass
class RuleOutcome:
    verdict: str
    primary_rule: str
    matched: list[Match]
    base_verdict: Optional[str]
    hold_reason: Optional[str]
    evidence: list[Evidence] = field(default_factory=list)
    compensation: Optional[Compensation] = None

    @property
    def matched_rules(self) -> list[str]:
        order = ["R6", "R7", "R3", "R4", "R5", "R1", "R2"]
        return sorted({m.rule for m in self.matched}, key=order.index)


def evaluate(store: Store, user_id: str, item_id: str, claimed_purchase_count: int = 0) -> RuleOutcome:
    pays = store.get_payments(user_id, item_id)
    grants = store.get_grants(user_id, item_id)
    events = store.get_item_events(user_id, item_id)
    comps = store.get_compensations(user_id, item_id)
    inventory = store.get_inventory(user_id, item_id)
    price = store.catalog.get(item_id, {}).get("price", 0)

    matched: list[Match] = []
    ev: list[Evidence] = []

    def hit(rule: str, reason: str, *evidence: Evidence) -> None:
        matched.append(Match(rule, reason))
        for e in evidence:
            e.rule = rule
            ev.append(e)

    grant_by_pid: dict[str, list[dict]] = {}
    for g in grants:
        grant_by_pid.setdefault(g["payment_id"], []).append(g)
    pays_by_id = {p["payment_id"]: p for p in pays}
    success_pays = [p for p in pays if p["status"] == "success"]
    removals = [e for e in events if e["action"] in REMOVAL_ACTIONS]
    last_removal = removals[-1] if removals else None

    # ---------- R1 결제 후 미지급 ----------
    ungranted = []
    for p in success_pays:
        gs = grant_by_pid.get(p["payment_id"], [])
        if not any(g["status"] == "success" for g in gs):
            ungranted.append(p)
            status = "실패" if gs else "기록 없음"
            hit("R1", f'{p["paid_at"][:16]} 결제 성공, 지급 {status}',
                Evidence(log="payment", id=p["payment_id"], field="status", value="success"),
                Evidence(log="grant", id=gs[0]["grant_id"] if gs else None, field="status",
                         value="failed" if gs else "기록 없음"))

    # ---------- R2 시스템 오류 소실 ----------
    r2 = bool(last_removal and last_removal["actor"] == "system" and last_removal["action"] == "delete"
              and last_removal.get("reason_code") in SYSTEM_ERROR_CODES)
    if r2:
        hit("R2", f'{last_removal["at"][:16]} 시스템 오류({last_removal["reason_code"]})로 소실',
            Evidence(log="item", id=last_removal["event_id"], field="reason_code",
                     value=last_removal["reason_code"]))

    # ---------- R3 결제 미완료 ----------
    if pays and not success_pays:
        statuses = sorted({p["status"] for p in pays})
        hit("R3", f'결제 {len(pays)}건 모두 {"/".join(statuses)}',
            *[Evidence(log="payment", id=p["payment_id"], field="status", value=p["status"]) for p in pays])

    # ---------- R4 유저 직접 처리 / R5 기간 만료 ----------
    if last_removal and last_removal["actor"] == "user" and last_removal["action"] in {"use", "delete", "trade"}:
        hit("R4", f'{last_removal["at"][:16]} 유저가 직접 {last_removal["action"]}',
            Evidence(log="item", id=last_removal["event_id"], field="actor/action",
                     value=f'user/{last_removal["action"]}'))
    if last_removal and last_removal["action"] == "expire" and last_removal["actor"] == "system":
        hit("R5", f'{last_removal["at"][:10]} 기간 만료',
            Evidence(log="item", id=last_removal["event_id"], field="action", value="expire"))

    # 보상 후보와 예정 금액
    compensation = None
    if ungranted:
        compensation = Compensation(item_id=item_id, item_name=store.item_name(item_id),
                                    quantity=len(ungranted), amount=sum(p["amount"] for p in ungranted))
    elif r2:
        compensation = Compensation(item_id=item_id, item_name=store.item_name(item_id),
                                    quantity=1, amount=price)

    # ---------- R6 중복·고액 ----------
    recent = [c for c in comps if store.now - parse_ts(c["compensated_at"]) <= timedelta(days=DUPLICATE_WINDOW_DAYS)]
    for c in recent:
        hit("R6", f'{c["compensated_at"][:10]}에 같은 아이템 보상 이력 ({DUPLICATE_WINDOW_DAYS}일 이내)',
            Evidence(log="compensation", id=c["compensation_id"], field="compensated_at",
                     value=c["compensated_at"][:10]))
    if compensation and compensation.amount > COMP_AMOUNT_LIMIT:
        hit("R6", f"보상 예정 금액 {compensation.amount:,}원이 한도({COMP_AMOUNT_LIMIT:,}원) 초과",
            Evidence(log="payment", id=None, field="amount", value=f"{compensation.amount:,}원"))

    # ---------- R7 로그 불일치·계정 이상 ----------
    for g in grants:  # (1) 결제 실패 건에 지급 성공 기록
        p = pays_by_id.get(g["payment_id"])
        if g["status"] == "success" and p and p["status"] == "failed":
            hit("R7", "결제 실패 건에 지급 성공 기록이 있음 (로그 불일치)",
                Evidence(log="payment", id=p["payment_id"], field="status", value="failed"),
                Evidence(log="grant", id=g["grant_id"], field="status", value="success"))
    granted_ok = sum(1 for g in grants if g["status"] == "success")
    if granted_ok and not removals and inventory < granted_ok:  # (2) 소실 기록 없이 보유만 사라짐
        hit("R7", f"지급 {granted_ok}건인데 소실 기록 없이 보유 수량이 {inventory}개",
            Evidence(log="inventory", id=None, field="quantity", value=str(inventory)))
    if claimed_purchase_count and claimed_purchase_count > len(success_pays):  # (3) 주장 횟수 > 로그
        hit("R7", f"문의에서 {claimed_purchase_count}번 결제했다고 했지만 성공 결제 로그는 {len(success_pays)}건",
            Evidence(log="inquiry", id=None, field="claimed_purchase_count", value=str(claimed_purchase_count)))
    if not pays and not grants and not events:  # (4) 확인할 로그 없음
        hit("R7", "이 아이템에 대한 결제·지급·소실 로그가 없음",
            Evidence(log="payment", id=None, field="-", value="기록 없음"))
    if last_removal and last_removal["actor"] == "user" and last_removal["action"] in {"delete", "trade"}:
        sus = suspicious_logins(store, user_id, parse_ts(last_removal["at"]))  # (5) 계정 도용 의심
        for lg in sus:
            hit("R7", f'{last_removal["action"]} 직전 {lg["login_at"][5:16].replace("T", " ")}에 처음 보는 기기/국가에서 접속 '
                      f'({lg["device_id"]}, {lg["ip_country"]})',
                Evidence(log="login", id=lg["device_id"], field="ip_country", value=lg["ip_country"]))

    # ---------- 우선순위 적용 ----------
    rules = {m.rule for m in matched}
    base = "거절" if rules & set(REJECT_RULES) else "보상" if rules & set(COMP_RULES) else None
    holds = [m for m in matched if m.rule in HOLD_RULES]
    if holds:
        verdict, primary, hold_reason = "추가확인", holds[0].rule, " / ".join(dict.fromkeys(m.reason for m in holds))
    elif base == "거절":
        verdict, primary, hold_reason = "거절", next(m.rule for m in matched if m.rule in REJECT_RULES), None
    elif base == "보상":
        verdict, primary, hold_reason = "보상", next(m.rule for m in matched if m.rule in COMP_RULES), None
    else:
        verdict, primary, hold_reason = "추가확인", "NONE", "어떤 규칙에도 해당하지 않음"

    return RuleOutcome(
        verdict=verdict, primary_rule=primary, matched=matched,
        base_verdict=base if verdict == "추가확인" else None, hold_reason=hold_reason,
        evidence=ev, compensation=compensation if verdict == "보상" or base == "보상" else None,
    )


def suspicious_logins(store: Store, user_id: str, at) -> list[dict]:
    """삭제·거래 직전 24시간 안의 접속 중, 그 전 30일 동안 본 적 없는 기기나 국가."""
    window_start = at - timedelta(hours=SUSPICIOUS_LOGIN_WINDOW_HOURS)
    history_start = window_start - timedelta(days=DEVICE_HISTORY_DAYS)
    logins = store.get_logins(user_id, days=365)
    history = [l for l in logins if history_start <= parse_ts(l["login_at"]) < window_start]
    known_devices = {l["device_id"] for l in history}
    known_countries = {l["ip_country"] for l in history}
    return [l for l in logins if window_start <= parse_ts(l["login_at"]) <= at
            and (l["device_id"] not in known_devices or l["ip_country"] not in known_countries)]
