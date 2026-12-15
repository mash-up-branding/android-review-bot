"""리뷰매숑이: PR을 수집해 Claude로 리뷰하고 결과를 게시한다.

    python review.py --pr 123 [--repo owner/name] [--dry-run]
    python review.py --recheck-sha <sha> [--repo owner/name] [--dry-run]   # CI 완료 후 ②만 다시 판정

환경 변수 (로컬에서는 .env에 둔다. .env.example 참고)
    GITHUB_TOKEN                   App 설치 토큰 (로컬 dry-run은 `gh auth token`)
    ANTHROPIC_API_KEY              리뷰 전용 workspace 키 (recheck에는 필요 없다)
    ANTHROPIC_API_KEY_EXPIRES_AT   키 만료일 YYYY-MM-DD (선택)
    GITHUB_REPOSITORY, PR_NUMBER   --repo, --pr 기본값
    GITHUB_RUN_ID                  마커에 남길 실행 ID
"""

from __future__ import annotations

import argparse
import os

from dotenv import load_dotenv

from .github.client import GitHub
from .output.publish import print_dry_run, publish
from .pipeline import review_pull_request
from .recheck import recheck


def main() -> int:
    # 로컬 실행용. 이미 있는 환경 변수(Actions 시크릿)는 덮어쓰지 않는다
    load_dotenv()
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY"))
    parser.add_argument("--pr", type=int, default=int(os.environ.get("PR_NUMBER") or 0))
    parser.add_argument("--recheck-sha", help="이 커밋이 head인 PR의 최종 판단을 ②만 다시 읽어 갱신한다")
    parser.add_argument("--dry-run", action="store_true", help="게시하지 않고 결과만 출력한다")
    args = parser.parse_args()
    if not args.repo:
        parser.error("--repo가 필요하다")
    if not args.recheck_sha and not args.pr:
        parser.error("--pr 또는 --recheck-sha가 필요하다")
    if not os.environ.get("GITHUB_TOKEN"):
        parser.error("GITHUB_TOKEN이 필요하다(환경 변수 또는 .env)")

    gh = GitHub(os.environ["GITHUB_TOKEN"], args.repo)
    if args.recheck_sha:
        recheck(gh, args.recheck_sha, args.dry_run)
        return 0
    run_id = os.environ.get("GITHUB_RUN_ID", "local")
    review = review_pull_request(gh, args.pr, run_id)
    if args.dry_run:
        print_dry_run(review)
    else:
        publish(gh, review)
    return 0
