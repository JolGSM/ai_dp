import logging

from fastapi import Depends
from fastapi.security import HTTPBearer, HTTPAuthCredentials
from jose import JWTError, jwt

from .config import settings
from .exceptions import AuthTokenInvalid

logger = logging.getLogger(__name__)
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
        logger.debug(f"Token verified for user: {payload.get('sub', 'unknown')}")
        return payload
    except JWTError as e:
        logger.warning(f"JWT error: {str(e)}")
        raise AuthTokenInvalid(f"Invalid token: {str(e)}")
    except Exception as e:
        logger.error(f"Token verification error: {str(e)}")
        raise AuthTokenInvalid(f"Token verification failed: {str(e)}")
