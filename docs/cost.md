# 비용과 한도

## 예상 비용

가정: 월 PR 20개 + 재리뷰 10회 = **월 30회**. 2026년 3~4월 팀 시절 실적(월 약 25개)을 1인 기준으로 낮춘 값이다.

Opus 5.5 단가(100만 토큰당): 입력 $4 / 출력 $20 / 캐시 읽기 $0.20 / 캐시 쓰기 $5

| PR 유형 | 입력 | 출력 (사고 포함) | 1회 비용 |
|---|---|---|---|
| 작은 PR, 1회 호출 | 약 30K | 약 8K | 약 $0.3 |
| 보통 PR, 도구 사용 5턴 | 누적 약 150K (대부분 캐시 읽기) | 약 15K | 약 $0.5~0.6 |
| 대형 PR (크기 제한 아래 최대치) | 100K 이상 | 약 20K | $1~2 |

- 위 표는 기획 시점의 effort `medium`, 8턴 기준 추정이다. 지금은 effort `high`, 12턴이라 출력(사고 토큰)과 턴 수가 늘어 더 비쌀 수 있다.
- 월 **$10~20**을 예상했고, 대형 PR이 몇 개 섞이면 $25~30까지 오를 수 있다.
- 비용의 절반 이상이 출력(사고 토큰)이다. 줄이려면 effort부터 조정한다.
- Sonnet 5.5(입력 $2 / 출력 $10)로 바꾸면 약 절반이 된다.
- 턴마다 Actions 로그에 누적 토큰과 추정 비용을 남긴다([llm.md](llm.md#사용량-로그)). 운영 첫 2주 실측으로 이 표를 고친다.

## 한도

| 위치 | 설정 | 값 |
|---|---|---|
| Console | 봇 전용 workspace와 API 키 | `pr-review-bot` |
| Console | workspace 월 spend limit | $30 |
| Console | org 월 spend limit | $50 (Start tier 상한 $500 아래) |
| Console | workspace 출력 토큰 분당 한도(OTPM) | 50K (루프 폭주 방지) |
| Console | 크레딧 자동 충전 | 끔 |
| 봇 코드 | 크기 제한(2,000줄·50파일), 루프 12턴, `max_tokens` 16K, 도구 결과 길이 제한 | `reviewbot/config.py` |
| 워크플로 | push마다 리뷰하지 않음, PR당 동시 실행 1개, job 20분 제한 | 앱 레포 `pr-review.yml` |

spend limit에 걸리면 API가 에러를 준다. 직접 설정한 workspace 한도와 크레딧 부족은 400 `invalid_request_error`, tier 상한은 429 `enforced_spend_limit_reached`다. 봇은 이 에러를 잡아 "한도 초과로 리뷰 생략" 요약과 `neutral` 체크를 남긴다([llm.md](llm.md#실패-처리)).
