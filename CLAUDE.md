# CLAUDE.md

이 레포를 고칠 때 지킬 것만 적는다. 설계와 이유는 [docs/](docs/README.md)에, 사용법은 [README.md](README.md)에 있다. 특정 파일을 고칠 때 필요한 지침은 `.claude/rules/`에 있고, 해당 파일을 다룰 때 로드된다.

| 규칙 파일 | 다루는 것 |
|---|---|
| [`docs.md`](.claude/rules/docs.md) | 문서 작성, 내용별 원본 위치, 지침 파일 분리 |
| [`llm.md`](.claude/rules/llm.md) | Claude 호출, 도구, 프롬프트 |
| [`review-output.md`](.claude/rules/review-output.md) | 최종 판단, 게시, 마커 호환성 |
| [`triage.md`](.claude/rules/triage.md) | 허용 변경 유형, 심각도 기준 |
| [`python.md`](.claude/rules/python.md) | 코드 스타일, 실패 처리 |
| [`action.md`](.claude/rules/action.md) | composite action, 환경 변수, 배포 |

로드되는 경로는 각 파일의 `paths` frontmatter가 정한다.

## 항상 지킬 것

- 모델은 JSON만 돌려주고, 게시와 최종 판단은 봇 코드가 한다.
- PR 코드는 checkout하지도 실행하지도 않는다. GitHub API로만 읽는다.
- 한 내용은 한 곳에만 쓰고 다른 곳에서는 링크한다. 원본 위치는 [`.claude/rules/docs.md`](.claude/rules/docs.md)에 있다.
- 코드를 바꾸면 같은 커밋에서 관련 docs와 `prompts/`도 고친다. 무엇을 함께 고칠지는 해당 규칙 파일의 "함께 고칠 곳"에 있다.

## 확인 방법

테스트 코드와 린터는 없다. 바꾼 뒤 아래 순서로 확인한다.

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt   # 처음 한 번
.venv/bin/python -m compileall -q reviewbot review.py                 # 문법 확인
.venv/bin/python review.py --repo mash-up-branding/mashup_Android --pr <번호> --dry-run
```

- dry-run은 게시하지 않지만, Claude를 호출하는 PR이면 **API 비용이 든다**. 문서만 바꾼 PR처럼 호출 생략 유형 PR로 먼저 흐름을 확인한다.
- dry-run에는 `.env`의 `GITHUB_TOKEN`(`gh auth token`)과 `ANTHROPIC_API_KEY`가 필요하다. `.env`는 커밋하지 않는다.

## 커밋

- 메시지는 한국어로, 제목은 `<이모지> ~하기` 형식으로 쓴다. 본문에는 무엇을 왜 바꿨는지 적는다.
- 이모지: 🧸 기능, 🐛 버그 수정, ♻️ 리팩터링, 🧀 빌드·의존성, 🌱 문서, 🍰 테스트. 앱 레포의 [Commit Rule](https://github.com/mash-up-branding/mashup_Android#commit-rule)을 바탕으로 하고, 리팩터링은 이 레포 히스토리대로 ♻️를 쓴다.
- 코드와 문서를 함께 바꿨으면 한 커밋에 넣는다.
- 이 레포에 머지해도 앱 레포에는 바로 반영되지 않는다. 배포 방법은 [`.claude/rules/action.md`](.claude/rules/action.md#배포)에 있다.
