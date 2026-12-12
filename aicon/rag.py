"""정책 문서와 과거 처리 사례를 검색하는 경량 RAG.

외부 임베딩 API 없이 동작하도록 BM25 + 한글 글자 2-gram 토큰을 쓴다.
(문서가 수십 개 수준이라 임베딩 없이도 충분하고, 오프라인 데모에서도 그대로 동작한다.)
"""
from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache

from .config import POLICY_PATH
from .store import load_store


def tokenize(text: str) -> list[str]:
    text = text.lower()
    words = re.findall(r"[a-z0-9_]+|[가-힣]+|[぀-ヿ一-鿿]+", text)
    tokens: list[str] = []
    for w in words:
        tokens.append(w)
        if not w.isascii() and len(w) > 1:
            tokens.extend(w[i:i + 2] for i in range(len(w) - 1))
    return tokens


@dataclass
class Doc:
    doc_id: str
    title: str
    text: str


class BM25:
    def __init__(self, docs: list[Doc], k1: float = 1.4, b: float = 0.75) -> None:
        self.docs = docs
        self.k1, self.b = k1, b
        self.tfs = [Counter(tokenize(d.title + " " + d.text)) for d in docs]
        self.lens = [sum(tf.values()) for tf in self.tfs]
        self.avg = sum(self.lens) / max(len(self.lens), 1)
        df: Counter = Counter()
        for tf in self.tfs:
            df.update(tf.keys())
        n = len(docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def search(self, query: str, k: int = 3) -> list[tuple[Doc, float]]:
        q = tokenize(query)
        scored = []
        for doc, tf, ln in zip(self.docs, self.tfs, self.lens):
            s = 0.0
            for t in q:
                if t in tf:
                    f = tf[t]
                    s += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * ln / self.avg))
            if s > 0:
                scored.append((doc, round(s, 2)))
        return sorted(scored, key=lambda x: -x[1])[:k]


def _policy_docs() -> list[Doc]:
    text = POLICY_PATH.read_text(encoding="utf-8")
    docs: list[Doc] = []
    for block in re.split(r"\n(?=##+ )", text):
        lines = block.strip().splitlines()
        if not lines or not lines[0].startswith("##"):
            continue
        title = lines[0].lstrip("# ").strip()
        m = re.match(r"([RH]\d)\b", title)
        doc_id = m.group(1) if m else title
        docs.append(Doc(doc_id, title, "\n".join(lines[1:]).strip()))
    return docs


@lru_cache(maxsize=1)
def policy_index() -> BM25:
    return BM25(_policy_docs())


@lru_cache(maxsize=1)
def case_index() -> BM25:
    cases = load_store().past_cases
    return BM25([Doc(c["case_id"], f'{c["verdict"]} {" ".join(c["rules"])}', c["summary"]) for c in cases])


def search_policy(query: str, k: int = 3) -> list[dict]:
    return [{"section": d.doc_id, "title": d.title, "text": d.text, "score": s}
            for d, s in policy_index().search(query, k)]


def search_cases(query: str, k: int = 3) -> list[dict]:
    cases = {c["case_id"]: c for c in load_store().past_cases}
    return [{**cases[d.doc_id], "score": s} for d, s in case_index().search(query, k)]


def policy_section(rule_id: str) -> dict | None:
    for d in policy_index().docs:
        if d.doc_id == rule_id:
            return {"section": d.doc_id, "title": d.title, "text": d.text}
    return None
