"""리뷰매숑이 진입점. 구현은 reviewbot 패키지에 있다(reviewbot/cli.py 참고).

    python review.py --pr 123 [--repo owner/name] [--dry-run]
"""

import sys

from reviewbot.cli import main

if __name__ == "__main__":
    sys.exit(main())
