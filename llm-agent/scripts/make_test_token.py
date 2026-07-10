"""로컬 테스트용 JWT 발급 (백엔드 auth-service 대용).

사용 예 (llm-agent/ 에서 실행):
    uv run python scripts/make_test_token.py            # user_id=1
    uv run python scripts/make_test_token.py 42
"""

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from jose import jwt

from app.core.config import settings


def main() -> None:
    user_id = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    token = jwt.encode(
        {"user_id": user_id, "exp": datetime.now(timezone.utc) + timedelta(days=1)},
        settings.jwt_secret_key,
        algorithm="HS256",
    )
    print(token)


if __name__ == "__main__":
    main()
