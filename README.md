# 리뷰매숑이 (android-review-bot)

Claude API로 Android PR을 리뷰하는 GitHub Actions 봇이다. 모델은 결과를 JSON으로만 돌려주고, 검증·게시·최종 판단은 봇 코드가 한다. 설계는 [mashup_Android의 AI PR 리뷰 봇 기획서](https://github.com/mash-up-kr/mashup_Android/blob/develop/docs/ai/pr-review-bot-plan.md)를 따른다.

| 파일 | 역할 |
|---|---|
| `review.py` | 진입점. `reviewbot.cli.main`을 부른다 |
| `reviewbot/cli.py` | 인자·환경 변수 처리, dry-run/게시 분기 |
| `reviewbot/pipeline.py` | PR 수집 → 사전 판정 → LLM 호출 → 결과 정리 흐름 |
| `reviewbot/config.py` | 모델, 한도, 심각도 같은 튜닝 값 |
| `reviewbot/github/client.py` | GitHub API 클라이언트 |
| `reviewbot/github/pull_request.py` | PR·변경 파일 수집 |
| `reviewbot/github/checks.py` | ② 필수 체크(CI) 상태 |
| `reviewbot/triage.py` | ① 허용 변경 유형 판정 |
| `reviewbot/llm/prompt.py` | 시스템 프롬프트(프롬프트 문서 + Rule)와 사용자 메시지 조립 |
| `reviewbot/llm/tools.py` | 모델이 PR head를 읽는 도구(`read_file`, `list_dir`, `find_files`, `search_code`) |
| `reviewbot/llm/session.py` | LLM 호출 루프와 출력 스키마 |
| `reviewbot/llm/usage.py` | 토큰 사용량과 추정 비용 |
| `reviewbot/llm/errors.py` | API 에러를 요약 코멘트 문장으로 바꾸기 |
| `reviewbot/review.py` | 지적·리뷰 결과 모델과 ③ 최종 판단 |
| `reviewbot/output/render.py` | 요약·인라인 코멘트 마크다운 렌더링 |
| `reviewbot/output/publish.py` | GitHub 게시와 dry-run 출력 |
| `prompts/prompt.md` | 시스템 프롬프트 |
| `prompts/severity.md` | 심각도 기준과 허용 변경 유형. 시스템 프롬프트에 함께 들어간다 |

리뷰 대상 레포의 `.claude/rules/*.md`도 PR base 브랜치 기준으로 읽어 시스템 프롬프트에 붙인다. frontmatter에 `paths`가 있는 Rule은 변경 파일 경로에 맞을 때만 붙인다.

## 로컬 dry-run

게시하지 않고 결과만 출력한다. Claude를 호출하는 PR이면 API 비용이 든다.

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env   # ANTHROPIC_API_KEY, GITHUB_TOKEN(`gh auth token` 값)을 채운다
.venv/bin/python review.py --repo mash-up-kr/mashup_Android --pr <번호> --dry-run
```

`.env`는 git에 올리지 않는다. 셸에 같은 이름의 환경 변수가 있으면 그 값이 우선한다. GitHub Actions에서는 `.env` 없이 시크릿이 환경 변수로 들어온다.

## 리뷰 대상 레포에 필요한 시크릿과 variable

| 종류 | 이름 | 용도 |
|---|---|---|
| Variable | `REVIEW_BOT_CLIENT_ID` | App 설치 토큰 발급 |
| Secret | `REVIEW_BOT_PRIVATE_KEY` | App 설치 토큰 발급 |
| Secret | `ANTHROPIC_API_KEY` | Claude API 호출 |
| Variable | `ANTHROPIC_API_KEY_EXPIRES_AT` | API 키 만료일(`YYYY-MM-DD`). 만료 14일 전부터 요약에 경고를 남긴다 |

API 키를 교체할 때는 `ANTHROPIC_API_KEY`와 `ANTHROPIC_API_KEY_EXPIRES_AT`을 **함께** 바꾼다.
