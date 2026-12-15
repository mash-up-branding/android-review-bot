# 보안

| 위험 | 대응 |
|---|---|
| PR이 봇 코드를 고쳐 시크릿을 빼냄 | 봇 코드는 앱 레포 워크플로가 커밋 SHA로 고정해 부르는 봇 레포 버전만 실행된다. PR 코드는 checkout하지도 실행하지도 않고 GitHub API로만 읽는다 |
| PR이 워크플로를 고쳐 시크릿을 빼냄 | `pull_request` 트리거는 PR head의 워크플로 파일로 실행된다. 같은 레포에 브랜치를 올릴 수 있는 write 권한자는 PR에서 `pr-review.yml`을 고쳐 시크릿에 접근할 수 있다. 아래 spend limit과 App 권한 범위로 피해를 묶는다 |
| fork PR | 워크플로 조건 `head.repo.full_name == github.repository`로 뺀다. `pull_request`는 fork PR에 시크릿을 주지 않는다 |
| 프롬프트 인젝션 | 모델은 읽기 도구만 가진다. PR 내용은 데이터 태그 안에 넣고 닫는 태그를 이스케이프한다. 게시는 코드가 하고, 위치·길이·마커도 코드가 검증한다. 최종 판단의 ①②③도 코드가 정한다. 결과는 승인이 아니라 비필수 체크뿐이다 |
| 도구로 레포 밖 경로 읽기 | 도구는 레포 루트 기준 상대 경로만 받고, `..`·절대 경로·`~`·역슬래시는 거부한다. 모두 GitHub API로 읽으므로 러너의 파일 시스템에는 닿지 않는다 |
| 재리뷰 남용 | 재리뷰 코멘트는 작성자 `JaesungLeee`만 실행할 수 있다 |
| CI 완료 후 재판정(`workflow_run`) | `workflow_run`은 PR head가 아니라 기본 브랜치의 워크플로 파일로 실행되므로 PR이 이 job을 고칠 수 없다. Claude를 호출하지 않아 API 키를 넘기지 않고, PR 코드도 checkout하지 않는다. 앱 레포 job 조건으로 fork PR의 CI 실행은 뺀다(`head_repository.full_name == github.repository`) |
| 액션 입력으로 셸 주입 | `action.yml`은 입력값과 경로를 모두 `env`로 넘기고, `run` 스크립트에 `${{ }}`를 넣지 않는다 |
| API 키 유출 | 봇 전용 workspace 키를 쓰고, workspace spend limit으로 피해 상한을 둔다([cost.md](cost.md#한도)) |

## `pull_request`를 쓰는 이유

처음에는 base 브랜치의 워크플로로 실행되는 `pull_request_target`을 쓰려 했다. PR이 워크플로를 고쳐도 시크릿을 빼낼 수 없기 때문이다. 하지만 GitHub는 public 레포에서 `pull_request_target`을 기본 정책으로 막아 워크플로가 `startup_failure`로 끝난다([문서](https://docs.github.com/en/actions/reference/security/securely-using-pull_request_target#default-policy-for-pull_request_target)).

`pull_request`로 바꾸면서 "PR이 워크플로를 고쳐 시크릿을 빼냄" 위험을 워크플로 구조로 막지 못하게 됐다. 다만 write 권한자는 이미 `develop`에 워크플로를 머지해 시크릿에 접근할 수 있으므로, 새로 생기는 위험은 "머지 없이 PR만으로"라는 차이다. 이 위험은 받아들이고 spend limit으로 피해를 묶는다.
