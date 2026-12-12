"""판정별 답변 템플릿. AI 답변 초안을 쓸 수 없을 때(오프라인 모드, AI·규칙 불일치) 사용한다."""
from __future__ import annotations

from .store import Store


def template_reply(store: Store, inquiry: dict, verdict: str, primary_rule: str,
                   compensation=None) -> str:
    item = store.item_name(inquiry["item_id"])
    ja = any("぀" <= ch <= "ヿ" for ch in inquiry["text"])
    if verdict == "보상" and compensation:
        if ja:
            return (f"お問い合わせいただきありがとうございます。ログを確認したところ、「{item}」が正常に"
                    f"お届けできていなかったことを確認しました。{compensation.quantity}個を再付与いたします。"
                    "ご不便をおかけして申し訳ございません。")
        return (f"고객님, 문의 주셔서 감사합니다. 로그를 확인한 결과 '{item}' 아이템이 정상적으로 지급되지 않은 것을 "
                f"확인했습니다. {compensation.quantity}개를 다시 지급해 드리겠습니다. 불편을 드려 죄송합니다.")
    if verdict == "거절":
        reason = {
            "R3": "해당 결제가 완료되지 않았거나 환불 처리된 것으로 확인됩니다. 결제 실패 시 출금은 보통 3영업일 안에 자동 취소됩니다.",
            "R4": "확인 결과 해당 아이템은 고객님 계정에서 직접 사용(이용권은 활성화)·삭제·거래된 기록이 있어 복구가 어렵습니다. 활성화된 이용권은 가방에서 사라지고 이용 기간 동안 효과가 적용됩니다.",
            "R5": "확인 결과 해당 아이템은 기간제 아이템으로, 이용 기간이 끝나 정상적으로 만료되었습니다.",
        }.get(primary_rule, "확인 결과 보상 대상에 해당하지 않습니다.")
        if ja:
            return "お問い合わせいただきありがとうございます。確認の結果、今回は補償の対象外となります。ご理解のほどお願いいたします。"
        return f"고객님, 문의 주셔서 감사합니다. {reason} 양해 부탁드립니다."
    if ja:
        return "お問い合わせいただきありがとうございます。担当者が追加で確認しておりますので、結果が出次第ご案内いたします。"
    return ("고객님, 문의 주셔서 감사합니다. 정확한 확인을 위해 담당자가 추가로 내용을 살펴보고 있습니다. "
            "확인이 끝나는 대로 다시 안내해 드리겠습니다.")
