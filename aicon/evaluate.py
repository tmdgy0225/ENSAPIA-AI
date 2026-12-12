"""30건 테스트셋 평가.

실행:
  python -m aicon.evaluate              # 기본 모드(API 키가 있으면 claude, 없으면 offline)
  python -m aicon.evaluate --mode offline
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime

from .agent import make_investigator, process
from .config import BASELINE_MINUTES, RUNTIME_DIR, default_mode
from .store import load_store

LABELS = ["보상", "거절", "추가확인"]


def run(mode: str | None = None, ids: list[str] | None = None, on_progress=None) -> dict:
    store = load_store()
    investigator = make_investigator(mode)
    rows = []
    targets = [q for q in store.inquiries if not ids or q["inquiry_id"] in ids]
    for i, q in enumerate(targets, 1):
        r = process(q["inquiry_id"], investigator, store)
        rows.append({
            "inquiry_id": q["inquiry_id"], "scenario": q["scenario"],
            "expected": q["expected_verdict"], "predicted": r.verdict,
            "correct": q["expected_verdict"] == r.verdict,
            "expected_rules": q["expected_rules"], "matched_rules": r.matched_rules,
            "hold_reason": r.hold_reason, "agent_ms": r.agent_ms,
            "ignored_claims": r.ignored_claims,
        })
        if on_progress:
            on_progress(i, len(targets), rows[-1])
    return summarize(rows, investigator.mode)


def summarize(rows: list[dict], mode: str) -> dict:
    n = len(rows)
    confusion = {e: {p: 0 for p in LABELS} for e in LABELS}
    for r in rows:
        confusion[r["expected"]][r["predicted"]] += 1
    # 위험 오판: 보상하면 안 되는 건을 '보상'으로 판정 (회사 손실)
    dangerous = [r for r in rows if r["predicted"] == "보상" and r["expected"] != "보상"]
    # 놓친 확인: 사람이 봐야 하는 건을 자동 판정 (고객 피해 위험)
    missed_hold = [r for r in rows if r["expected"] == "추가확인" and r["predicted"] != "추가확인"]
    holds = sum(1 for r in rows if r["predicted"] == "추가확인")
    avg_ms = sum(r["agent_ms"] for r in rows) / max(n, 1)
    return {
        "mode": mode, "run_at": datetime.now().isoformat(timespec="seconds"), "n": n,
        "accuracy": round(sum(r["correct"] for r in rows) / max(n, 1), 3),
        "hold_rate": round(holds / max(n, 1), 3),
        "dangerous_errors": len(dangerous), "missed_holds": len(missed_hold),
        "avg_agent_seconds": round(avg_ms / 1000, 2), "baseline_minutes": BASELINE_MINUTES,
        "confusion": confusion, "rows": rows,
    }


def save(result: dict) -> str:
    RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
    path = RUNTIME_DIR / f"eval_{result['mode']}.json"
    path.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    return str(path)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["claude", "offline"], default=default_mode())
    ap.add_argument("--ids", nargs="*", help="일부 문의만 평가 (예: Q01 Q20)")
    args = ap.parse_args()

    def progress(i, total, row):
        mark = "O" if row["correct"] else "X"
        print(f"[{i:2}/{total}] {mark} {row['inquiry_id']} 정답={row['expected']:<4} 예측={row['predicted']:<4} "
              f"{row['matched_rules']} {row['scenario']}")

    res = run(args.mode, args.ids, progress)
    print(f"\n모드={res['mode']}  정확도={res['accuracy']:.1%}  보류율={res['hold_rate']:.1%}  "
          f"위험 오판={res['dangerous_errors']}  놓친 확인={res['missed_holds']}  "
          f"평균 처리={res['avg_agent_seconds']}초")
    print("혼동행렬(행=정답, 열=예측):")
    print("          " + "  ".join(f"{l:>6}" for l in LABELS))
    for e in LABELS:
        print(f"{e:>8}  " + "  ".join(f"{res['confusion'][e][p]:>6}" for p in LABELS))
    print("저장:", save(res))


if __name__ == "__main__":
    main()
