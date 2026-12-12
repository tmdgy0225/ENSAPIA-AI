"""가짜 운영 DB. 실제 서비스에서는 이 부분이 사내 DB·API 조회로 바뀐다."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime
from functools import lru_cache

from .config import DATA_DIR


def parse_ts(s: str) -> datetime:
    return datetime.fromisoformat(s)


@dataclass
class Store:
    now: datetime
    catalog: dict[str, dict]
    payments: list[dict]
    grants: list[dict]
    item_events: list[dict]
    compensations: list[dict]
    logins: list[dict]
    inventory: list[dict]
    inquiries: list[dict]
    past_cases: list[dict] = field(default_factory=list)

    # ---- 조회 함수 (에이전트 도구가 이 함수들을 감싼다) ----
    def _filter(self, rows: list[dict], user_id: str, item_id: str | None = None) -> list[dict]:
        return [r for r in rows if r["user_id"] == user_id
                and (item_id is None or r["item_id"] == item_id)]

    def get_payments(self, user_id: str, item_id: str) -> list[dict]:
        return self._filter(self.payments, user_id, item_id)

    def get_grants(self, user_id: str, item_id: str) -> list[dict]:
        return self._filter(self.grants, user_id, item_id)

    def get_item_events(self, user_id: str, item_id: str) -> list[dict]:
        return sorted(self._filter(self.item_events, user_id, item_id), key=lambda r: r["at"])

    def get_compensations(self, user_id: str, item_id: str | None = None) -> list[dict]:
        return self._filter(self.compensations, user_id, item_id)

    def get_inventory(self, user_id: str, item_id: str) -> int:
        rows = self._filter(self.inventory, user_id, item_id)
        return rows[0]["quantity"] if rows else 0

    def get_logins(self, user_id: str, days: int = 40) -> list[dict]:
        rows = [r for r in self.logins if r["user_id"] == user_id
                and (self.now - parse_ts(r["login_at"])).days <= days]
        return sorted(rows, key=lambda r: r["login_at"])

    def inquiry(self, inquiry_id: str) -> dict:
        return next(q for q in self.inquiries if q["inquiry_id"] == inquiry_id)

    def item_name(self, item_id: str) -> str:
        return self.catalog.get(item_id, {}).get("name", item_id)


@lru_cache(maxsize=1)
def load_store() -> Store:
    logs = json.loads((DATA_DIR / "logs.json").read_text(encoding="utf-8"))
    inquiries = json.loads((DATA_DIR / "inquiries.json").read_text(encoding="utf-8"))
    past = json.loads((DATA_DIR / "past_cases.json").read_text(encoding="utf-8"))
    return Store(
        now=parse_ts(logs["now"]),
        catalog={c["item_id"]: c for c in logs["catalog"]},
        payments=logs["payments"], grants=logs["grants"], item_events=logs["item_events"],
        compensations=logs["compensations"], logins=logs["logins"],
        inventory=logs["inventory"], inquiries=inquiries, past_cases=past,
    )
