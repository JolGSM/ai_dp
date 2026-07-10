from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt

from app.core.config import settings
from app.core.exceptions import AuthTokenInvalid

# auto_error=False: 헤더 누락도 AI.md 에러 표(AUTH_TOKEN_INVALID 401) 형식으로 직접 처리
bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> int:
    if credentials is None:
        raise AuthTokenInvalid()
    try:
        payload = jwt.decode(credentials.credentials, settings.jwt_secret_key, algorithms=["HS256"])
        return payload["user_id"]
    except (JWTError, KeyError):
        raise AuthTokenInvalid()
