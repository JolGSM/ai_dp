from fastapi import Depends
from fastapi.security import HTTPBearer, HTTPAuthCredentials
from jose import JWTError, jwt

from .config import settings
from .exceptions import AuthTokenInvalid

security = HTTPBearer()


async def verify_token(credentials: HTTPAuthCredentials = Depends(security)) -> dict:
    """Verify JWT token from Authorization header."""
    token = credentials.credentials

    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        )
        return payload
    except JWTError as e:
        raise AuthTokenInvalid(f"Invalid token: {str(e)}")
    except Exception as e:
        raise AuthTokenInvalid(f"Token verification failed: {str(e)}")
