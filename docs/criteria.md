# 리뷰 기준

## 심각도

심각도 기준, 판정 원칙, 허용 변경 유형, 과거 리뷰 태그(`P0`~`P3`) 대응은 [`prompts/severity.md`](../prompts/severity.md)에 있다. 리뷰 봇은 이 문서를 시스템 프롬프트에 그대로 넣으므로, 기준을 바꾸면 리뷰 결과가 바로 바뀐다.

## 문서 구조

리뷰 전용 기준은 봇 레포에, 작성 AI와 함께 읽는 기준은 앱 레포에 둔다.

```txt
# 봇 레포 (이 레포)
prompts/prompt.md            # 리뷰 지침
prompts/severity.md          # 리뷰 전용 기준 (작성 AI에게는 로드되지 않음)

# 앱 레포
.claude/rules/*.md           # 공통 Rule(항상 읽음) / 경로별 Rule(paths frontmatter, 해당 코드를 볼 때 읽음)
AGENTS.md                    # 안내 문서: Rule·Guide 위치, 읽는 범위, 3회 규칙 (예정)
CLAUDE.md                    # @AGENTS.md (예정)
docs/ai/guides/*.md          # 상세 Guide, 필요할 때 읽음 (예정)
docs/ai/adr/*.md             # 판단한 이유 (예정)
```

- 리뷰 봇은 앱 레포의 `.claude/rules/*.md`만 읽는다([llm.md](llm.md#시스템-프롬프트)). Guide와 ADR은 읽지 않는다.
- 같은 피드백이 3번 반복되면 Rule 후보로 올린다.
- 초기 Rule은 지어내지 않는다. 과거 리뷰 수확 결과 중 사람이 고른 것만 넣는다.

## Rule 개선 스킬

> 아직 만들지 않았다. 앱 레포의 `.claude/skills/rule-report/`에 둘 예정이다.

로컬 Claude Code에서 실행한다. 사람이 한 명이라 Issue 체크박스나 정기 실행이 필요 없다.

1. **수집:** `collect.sh`가 `gh api`로 수집한다.
   - `--source=legacy`: 과거 팀 리뷰 코멘트. 봇 코멘트와 작성자 본인의 답글은 뺀다.
   - `--source=ai-feedback`: 봇 계정의 코멘트를 모은다. 지적 마커(`<!-- pr-review severity=… rule=… run=… -->`)로 심각도와 Rule을 연결하고, 내 반응(반박·동의 답글, resolve, 이후 수정 여부)을 붙인다.
2. **리포트:** 기존 Rule과 비교해 후보를 만든다. 후보마다 유형(신규/보강), 심각도, 반복 횟수, 근거 PR, 수정할 문서를 적는다.
3. **선택:** 대화로 후보를 고른다. 오래된 legacy 후보는 지금 코드에 맞는지 확인한다.
4. **Draft PR:** `docs/<설명>` 브랜치에 🌱 커밋을 만들고 `develop` 대상 Draft PR을 연다. 검토와 머지는 사람이 한다. 브랜치 규칙은 앱 레포의 [`git-workflow.md`](https://github.com/mash-up-branding/mashup_Android/blob/develop/.claude/rules/git-workflow.md), 커밋 규칙은 앱 레포 README의 Commit Rule을 따른다.

3단계 리포트에서 반복되는 변경 유형이 보이면 허용 변경 유형 후보로도 올린다.
