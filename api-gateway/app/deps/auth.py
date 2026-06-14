from fastapi import Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt
from typing import Optional
from app.core import settings, UnauthorizedException

security = HTTPBearer(auto_error=False)

def decode_token(token: str) -> Optional[dict]:
    """Decode JWT token"""
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM]
        )
        return payload
    except JWTError:
        return None

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> Optional[dict]:
    """Optional authentication"""
    if not credentials:
        return None
    
    payload = decode_token(credentials.credentials)
    if not payload:
        raise UnauthorizedException("Invalid token")
    
    return payload

async def require_auth(
    current_user: Optional[dict] = Depends(get_current_user)
) -> dict:
    """Required authentication"""
    if not current_user:
        raise UnauthorizedException()
    return current_user
