# 설정

앱 레포 워크플로 예시와 액션 입력은 [레포 README](../README.md#앱-레포에서-쓰기)에 있다.

## GitHub App

| 권한 | 수준 | 용도 |
|---|---|---|
| Contents | Read | 파일·Rule 읽기, tarball 받기 |
| Pull requests | Read & write | diff 읽기, 커밋으로 PR 찾기(재판정), 리뷰·코멘트 게시 |
| Checks | Read & write | `pr-review` 체크 생성, `build`·`lint` 결과 읽기 |
| Metadata | Read | 기본 |

- **이름은 리뷰매숑이.** 봇 계정 이름은 GitHub이 App 이름으로 만드는 slug를 따른다(`<slug>[bot]`). 한글 이름의 slug가 비거나 알아보기 어려우면 영문 이름(예: `review-mashong`)으로 만든다. 재리뷰 트리거 코멘트는 App 이름과 상관없다.
- 설치 범위는 앱 레포만 고른다("Only select repositories"). 액션도 토큰을 호출한 레포 하나로 한정해 발급한다.
- 액션은 App ID가 아니라 **Client ID**로 토큰을 발급한다.
- App의 webhook은 끈다. 이벤트는 Actions가 받는다.

## 앱 레포 시크릿·variable

이름과 용도는 [레포 README의 입력 표](../README.md#앱-레포에서-쓰기)에 있다. API 키 만료일 variable의 동작은 [review-flow.md](review-flow.md#실행-흐름) 6단계에 있다.

## Claude Console

workspace, spend limit, OTPM, 자동 충전 설정 값은 [cost.md](cost.md#한도)에 있다.

## 사전 준비 체크리스트

- [ ] GitHub App 생성(위 권한, webhook 끔), slug 확인
- [ ] 앱 레포에 App 설치(앱 레포만 선택)
- [ ] Console에서 봇 전용 workspace와 API 키 생성, [한도](cost.md#한도) 설정
- [ ] 앱 레포에 [입력 표](../README.md#앱-레포에서-쓰기)의 시크릿·variable 등록
- [ ] 앱 레포에 `pr-review.yml` 추가, 봇 액션을 커밋 SHA로 고정
