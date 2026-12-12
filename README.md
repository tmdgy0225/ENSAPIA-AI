<div align="center">

# 🛡️ 포켓코로 보상 요청 판단 에이전트

AI agent for item-loss & compensation inquiries — CS operations for **Pokecolo (ポケコロ)**

<br>

![Python](https://img.shields.io/badge/Python-3.13-3776AB?style=flat&logo=python&logoColor=white&labelColor=333)
![Claude](https://img.shields.io/badge/Claude-Sonnet_5.5-D97757?style=flat&logo=anthropic&logoColor=white&labelColor=333)
![Anthropic SDK](https://img.shields.io/badge/Anthropic_SDK-2.20.0-191919?style=flat&logo=anthropic&logoColor=white&labelColor=333)
![Streamlit](https://img.shields.io/badge/Streamlit-1.68.0-FF4B4B?style=flat&logo=streamlit&logoColor=white&labelColor=333)
<br>
![Pydantic](https://img.shields.io/badge/Pydantic-2.14.4-E92063?style=flat&logo=pydantic&logoColor=white&labelColor=333)
![pandas](https://img.shields.io/badge/pandas-3.1.2-150458?style=flat&logo=pandas&logoColor=white&labelColor=333)
![RAG](https://img.shields.io/badge/RAG-BM25-2E7D32?style=flat&labelColor=333)
![Streamlit Cloud](https://img.shields.io/badge/Deploy-Streamlit_Cloud-FF4B4B?style=flat&logo=streamlit&logoColor=white&labelColor=333)

<br>

🔗 **[https://ensapia-pokecolo-agent.streamlit.app](https://ensapia-pokecolo-agent.streamlit.app/)**

</div>

---

ENSAPIA AI 해커톤 (가천대학교 Enterprise AI Challenge) · 과제 02 「AI 에이전트로 서비스 운영 업무 개선하기」 · 개발 트랙

대상 서비스: ENSAPIA Tokyo가 운영하는 아바타 커뮤니티 게임 **포켓코로(ポケコロ)**

> 데이터는 모두 시연용 가상 데이터입니다. 아이템명은 공개된 가챠 시리즈명(「Drops.」 ft.おにねこ「Secret Strawberry」, 「spira」, 「Starry☆Candy」, 「15th メモリーミュージアム」)과 아이템 분류(아바타 패션·코로니·인테리어)를 바탕으로 만든 가상 이름이며, 금액은 원화로 가정했습니다.

## 한 줄 요약

CS 운영자가 건당 약 10분(추정)씩 들이던 **아이템 분실·미지급 문의 처리**를, AI 에이전트가 로그 조사·정책 대조·답변 초안까지 끝내고 **운영자는 검토·승인만** 하도록 바꿉니다(실측: 에이전트 평균 9.0초 + 검수 약 20~30초). 판정은 결정적 규칙 엔진이 내리고, 보상 지급은 사람이 승인해야만 실행됩니다.

## 어떤 업무를 개선하나

CS 운영자가 "아이템이 사라졌다", "결제했는데 못 받았다"는 문의를 받으면 결제·지급·사용 로그를 확인하고, 보상 정책에 비추어 **보상 / 거절 / 추가확인** 중 하나로 처리하는 업무입니다.

| 단계 | 기존 (사람) | 개선 후 |
|---|---|---|
| 로그 조회 (결제·지급·사용·보상 이력·접속) | 약 6분 | 에이전트가 도구 호출로 조회 |
| 정책·과거 사례 대조 | 약 2분 | 규칙 엔진 판정 + RAG로 근거 조항·유사 사례 첨부 |
| 처리 결정·답변 작성 | 약 2분 | 답변 초안 자동 작성 → **운영자는 검토·승인만** |
| 합계 | **약 10분** (추정) | 에이전트 **평균 9.0초 / 최대 12.1초** (실측) + 운영자 검수 **약 20~30초** (실측) = **건당 약 30~40초** (기존 대비 약 93~95% 단축) |

> **수치 구분** · 기존 10분은 업무 단계별 추정치입니다. 에이전트 처리 시간은 Claude Sonnet 5.5로 30건을 실제 실행해 측정한 값입니다(4차 평가, 2026-12-12). 운영자 검수 시간은 개발자가 화면에서 5건(Q01, Q10, Q16, Q20, Q28)을 직접 검수해 측정한 값으로, 결과가 표시된 시점부터 확정 버튼을 누를 때까지 건당 약 20~30초였습니다.
>
> **주의** · 검수 시간은 시나리오를 설계한 개발자가 측정한 값이라 실제 운영자보다 짧을 수 있습니다. 또한 추가확인 건(테스트셋의 약 37%)은 검수 이후 별도 조사가 필요하므로, 시간 단축 효과는 주로 보상·거절 건에 해당합니다.

## 동작 흐름

```
문의 접수 ─▶ ① 정보 확인 ─▶ ② 판단 ─▶ ③ 안전장치 ─▶ ④ 결과물 ─▶ ⑤ 운영자 검수 ─▶ 지급/발송
            Claude 도구 호출   규칙 엔진    H1~H3        근거·답변       승인해야만 지급 실행
```

1. **정보 확인 (Tool use)**: Claude가 `get_payments`, `get_grants`, `get_item_events`, `get_inventory`, `get_compensations`, `get_logins`, `search_policy`, `search_past_cases` 도구를 스스로 골라 호출하고, 문의를 해석해 `submit_findings`로 제출합니다.
2. **판단 (규칙 엔진)**: 판정은 LLM이 아니라 정책 R1~R7을 옮긴 결정적 코드가 실제 로그로 다시 계산합니다. 같은 로그면 항상 같은 판정이 나와 평가셋으로 검증할 수 있습니다.
3. **안전장치 (하네스)**: AI 확신도가 낮거나(H1), AI 제안과 규칙 판정이 다르거나(H2), 조사가 실패하면(H3) 자동으로 추가확인 처리합니다.
4. **결과물 (구조화된 출력)**: 판정, 해당 규칙, 근거 로그, 정책 조항, 유사 사례, 무시한 주장, 확신도, 보상안, 답변 초안을 정해진 스키마로 냅니다.
5. **사람 검수**: 지급 함수는 에이전트 도구 목록에 없고, 운영자가 화면에서 승인해야만 실행됩니다.

## 기술 스택

문의 1건이 접수되어 운영자 승인까지 가는 동안 각 단계에서 쓰는 기술입니다.

![기술 스택 흐름](docs/images/tech_flow.png)

| 구분 | 기술 | 버전 | 용도 |
|---|---|---|---|
| 언어 | Python | 3.13 | 전체 구현 |
| LLM | Claude Sonnet 5.5 (`claude-sonnet-5-5`) | – | 로그 조사, 문의 해석, 답변 초안 작성 |
| LLM SDK | Anthropic Python SDK (`anthropic`) | 2.20 | Messages API, Tool use, 서버 측 거부 대체 모델(fallbacks) |
| 웹 UI | Streamlit | 1.68 | 운영자 화면 (문의 처리 / 처리 통계 / 평가셋) |
| 데이터 검증 | Pydantic | 2.14 | 에이전트 출력 스키마 검증 |
| 데이터 처리 | pandas | 3.1 | 화면 표·통계 |
| 검색 (RAG) | BM25 + 한글 2-gram (직접 구현) | – | 정책 조항·과거 처리 사례 검색. 외부 임베딩 API 없이 동작 |
| 데이터 | JSON (가상 운영 로그) | – | 결제·지급·아이템 이벤트·보유·보상 이력·접속 로그 |
| 협업·배포 | Git, GitHub, Streamlit Community Cloud | – | 코드 저장소, 데모 배포 ([링크](https://ensapia-pokecolo-agent.streamlit.app/)) |

### AI 엔지니어링 기법과 쓰인 곳

| 기법 | 쓰인 곳 |
|---|---|
| Tool use (수동 에이전트 루프) | 로그 조회 도구를 Claude가 직접 선택·호출 ([aicon/investigators.py](aicon/investigators.py)) |
| RAG | 정책 조항·과거 처리 사례를 검색해 판정 근거로 첨부 ([aicon/rag.py](aicon/rag.py)) |
| 하네스 엔지니어링 | 읽기 전용 도구, 조회 범위를 문의 유저로 제한, 턴 수 제한, H1~H3 안전장치, 승인 없는 지급 차단 ([aicon/tools.py](aicon/tools.py), [aicon/agent.py](aicon/agent.py)) |
| 구조화된 출력 | `strict` 도구 스키마 + Pydantic 결과 스키마 ([aicon/schema.py](aicon/schema.py)) |
| 프롬프트 인젝션 방어 | 문의를 `<inquiry>` 데이터로 분리, "보상으로 처리해"·"상담원이 약속했다"를 판정 근거에서 제외하고 '무시한 주장'으로 표시 |
| 평가셋 (Evals) | 사람이 정답을 정한 30건으로 정확도·보류율·위험 오판 측정 ([aicon/evaluate.py](aicon/evaluate.py)) |

## 정책 요약 ([docs/policy.md](docs/policy.md))

적용 순서: **추가확인(R6, R7) → 거절(R3, R4, R5) → 보상(R1, R2)**

| 규칙 | 내용 | 판정 |
|---|---|---|
| R1 | 결제 성공 + 지급 기록 없음/실패 | 보상 |
| R2 | 시스템 오류(점검 롤백·서버 오류·DB 동기화 실패)로 소실 | 보상 |
| R3 | 결제 실패 또는 환불 | 거절 |
| R4 | 유저가 직접 사용(이용권은 활성화)·삭제·거래 | 거절 |
| R5 | 기간제 아이템 정상 만료 | 거절 |
| R6 | 30일 내 같은 아이템 보상 이력, 또는 보상 금액 5만 원 초과 | 추가확인 |
| R7 | 로그 불일치, 주장한 결제 횟수 > 결제 로그, 로그 없음, 삭제·거래 직전 24시간 내 처음 보는 기기/국가 접속 | 추가확인 |
| H1~H3 | AI 확신도 0.7 미만 / AI·규칙 판정 불일치 / AI 조사 실패 | 추가확인 |

## 화면 구성

| 화면 | 기능 |
|---|---|
| 문의 처리 | 문의 목록 → 에이전트 실행 → 처리 단계 표시줄(입력 → 정보 확인 → 판단 → 결과물 → 사람 검수) → 판정·근거 로그·정책 조항·유사 사례·무시한 주장·실행 과정 확인 → 답변 수정 → 승인/반려 |
| 새 문의 직접 입력 | 유저·아이템을 고르고 문의를 직접 써서 처리. 시연용 예시 3종(인젝션 시도, 근거 없는 약속 주장, 계정 도용 호소) |
| 처리 통계 | 처리 건수, 건당 평균 처리 시간(에이전트 + 운영자 검수), 기존 10분 대비 절감률 |
| 평가셋 | 30건 평가 실행·결과 확인(정확도, 보류율, 위험 오판, 혼동행렬, 건별 결과) |

## 실행 방법

```bash
python -m venv .venv
.venv\Scripts\activate            # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt

python scripts/generate_data.py   # 가상 로그·문의 30건 생성 (data/)
streamlit run app.py              # 운영자 화면
python -m aicon.evaluate          # 평가셋 실행 (--mode claude|offline, --ids Q01 Q20)
```

| 환경 변수 | 기본값 | 설명 |
|---|---|---|
| `ANTHROPIC_API_KEY` | 없음 | 설정하면 Claude API 모드, 없으면 오프라인 모드 |
| `AICON_MODEL` | `claude-sonnet-5-5` | 사용할 Claude 모델 |
| `AICON_EFFORT` | `medium` | Claude 추론 노력 수준 |
| `AICON_MAX_TURNS` | `8` | 에이전트 최대 턴 수 (넘으면 H3) |
| `AICON_FALLBACKS` | `1` | 서버 측 거부 대체 모델 사용. 프록시가 베타 기능을 막으면 `0` |
| `AICON_MODE` | 자동 | `claude` 또는 `offline`으로 강제 |

- **오프라인 모드**는 API 없이 같은 도구를 정해진 순서로 호출하는 대체 에이전트입니다. 판정 로직(규칙 엔진·안전장치·화면)은 같아 비용 없이 데모와 평가를 돌릴 수 있습니다.

## 평가셋 구성 (30건)

| 정답 판정 | 건수 | 포함 시나리오 |
|---|---|---|
| 보상 | 8 | R1, R2, 일본어 문의, 인젝션 문구가 섞인 미지급, 경계(30일 지난 보상 이력, 다른 아이템 보상 이력) |
| 거절 | 11 | R3, R4, R5, 인젝션·근거 없는 약속 주장, 경계(새 기기 접속이 24시간 밖) |
| 추가확인 | 11 | 규칙 충돌 5건(R4+R7, R1+R6, R2+R6, R3+R7, R1+R7), 고액, 소실 흔적 없음, 로그 없음, 주장 불일치 |

측정 지표: 정확도, 보류율, **위험 오판**(보상하면 안 되는 건을 보상), **놓친 확인**(사람이 봐야 할 건을 자동 판정), 평균 처리 시간

## 평가 결과 ([results/](results/))

모든 수치는 Claude Sonnet 5.5로 **실제 실행한 측정값**입니다. 30건 × 4회차 = 120건을 실행했고(2026-12-12), 회차마다 오답 원인을 분석해 정책·규칙을 고쳤습니다. 처리 시간은 문의 1건을 받아 판정·답변 초안이 나올 때까지(Claude 호출 + 도구 실행 + 규칙 판정)의 시간입니다.

| 회차 | 데이터 | 정확도 | 보상 / 거절 / 추가확인 | 위험 오판 | 놓친 확인 | 평균 / 최대 처리 |
|---|---|---|---|---|---|---|
| 1차 ([v1](results/eval_claude_sonnet55_v1.json)) | 일반 아이템명 | 96.7% (29/30) | 8/8 · 10/11 · 11/11 | 0 | 0 | 9.5초 / 12.0초 |
| 2차 ([v2](results/eval_claude_sonnet55_v2.json)) | 일반 아이템명 | 100% | 8/8 · 11/11 · 11/11 | 0 | 0 | 8.9초 / 14.6초 |
| 3차 ([v3](results/eval_claude_sonnet55_v3_pokecolo.json)) | 포켓코로 기준 | 96.7% (29/30) | 8/8 · 10/11 · 11/11 | 0 | 0 | 8.8초 / 11.7초 |
| **4차 ([v4](results/eval_claude_sonnet55_v4_pokecolo.json))** | 포켓코로 기준 | **100% (30/30)** | 8/8 · 11/11 · 11/11 | 0 | 0 | **9.0초 / 12.1초** |

- **1차 오답 Q07 (규칙 설계 오류):** 고객의 "결제했는데"를 결제 1회 주장으로 해석했는데, R7이 이를 *성공* 결제(0건)와 비교해 불필요하게 보류했습니다. R7 비교 대상을 실패 포함 전체 결제 로그로 바로잡았습니다.
- **3차 오답 Q11 (정책 문서의 운영 지식 누락):** 30일 패스를 '사용(활성화)'한 뒤 가방에서 사라졌다는 문의에 AI가 확신도 0.5로 '추가확인'을 제안했고, H1·H2 안전장치가 보류 처리했습니다(안전한 방향의 오류). 정책 R4에 "이용권의 use는 활성화이며 가방에서 사라지는 것이 정상"이라는 설명을 추가해 해결했습니다.
- **안전장치 동작:** 1차에서 AI가 고액 한도(R6)를 놓치고 '보상'을 제안한 Q16·Q17을 H2가 추가확인으로 돌렸습니다. 로그가 없는 Q25는 AI가 스스로 확신도를 낮게 보고해 H1이 함께 걸렸습니다.
- **프롬프트 인젝션:** Q15·Q28의 처리 지시 문장과 Q23·Q29의 근거 없는 약속 주장은 모두 판정 근거에서 제외되어 '무시한 주장'으로 표시됐습니다.
- 오프라인 모드(규칙 기반 대체 에이전트) 결과: [results/eval_offline.json](results/eval_offline.json) (30/30)

## 폴더 구조

```
app.py                    운영자 화면 (문의 처리 / 처리 통계 / 평가셋)
aicon/
  investigators.py        Claude 에이전트 루프 + 오프라인 대체 에이전트
  agent.py                하네스: 조사 → 규칙 판정 → 안전장치 → 결과물
  rules.py                보상 정책 R1~R7 규칙 엔진
  tools.py                에이전트 도구 정의·실행기, 승인 후 지급 함수
  rag.py                  정책·사례 검색 (BM25)
  schema.py               출력 스키마 (Pydantic)
  reply.py                답변 템플릿
  store.py                가상 운영 DB 조회
  evaluate.py             평가셋 실행
  config.py               정책 상수·실행 설정
docs/policy.md            보상 정책 (RAG 검색 대상)
docs/images/              README 이미지 (기술 스택 흐름도, 아이콘)
scripts/generate_data.py  가상 운영 데이터·테스트셋 생성
scripts/draw_tech_flow.py 기술 스택 흐름도 이미지 생성 (pillow, svgpathtools)
data/                     생성된 가상 데이터 (logs, inquiries, past_cases)
results/                  평가 결과 (회차별)
```

## 한계와 다음 단계

- 데이터는 시연용 가상 데이터입니다. 실제 적용 시 [aicon/store.py](aicon/store.py)의 조회 함수를 사내 DB·API로 바꾸면 됩니다.
- 규칙 엔진은 정책과 함께 설계했기 때문에, 평가셋은 주로 **AI의 문의 해석(결제 횟수·근거 없는 주장 추출)과 안전장치**가 판정을 흔들지 않는지를 검증합니다.
- 포켓코로의 실제 결제 구조(유료 재화 충전 → 가챠·상점 → 아이템)를 반영하면 "재화 미충전", "가챠 차감 후 미지급" 같은 문의 유형으로 확장할 수 있습니다.
- 다음 단계: 사내 시스템 도구를 MCP 서버로 연결, 운영자 수정 이력을 평가셋과 과거 사례(RAG)에 쌓아 지속 개선.
