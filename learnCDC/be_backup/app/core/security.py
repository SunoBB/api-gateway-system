from datetime import datetime, timedelta, timezone
from typing import Optional, Tuple
from jose import jwt, JWTError
from fastapi import HTTPException, status
from passlib.context import CryptContext
import hashlib
import os

SECRET_KEY = os.getenv("SECRET_KEY", "your_default_secret_key")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 30))
REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", 7))

pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
    bcrypt__rounds=12
)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """
    Tao access token JWT tu payload va thoi gian het han.

    Tra ve:
        str: JWT access token.
    """
    to_encode = data.copy()
    to_encode["type"] = "access"
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire, "iat": datetime.now(timezone.utc)})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def create_refresh_token(data: dict) -> str:
    """
    Tao refresh token JWT tu payload.

    Tra ve:
        str: JWT refresh token.
    """
    to_encode = data.copy()
    to_encode["type"] = "refresh"
    expire = datetime.now(timezone.utc) + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode.update({"exp": expire, "iat": datetime.now(timezone.utc)})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def verify_token(token: str, token_type: str) -> Tuple[str, str, str, str]:
    """
    Xac thuc token va tra ve thong tin user trong payload.

    Tra ve:
        tuple: (email, user_id, user_name, role)
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        if payload.get("type") != token_type:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token type")

        email = payload.get("sub")
        user_id = payload.get("user_id")
        user_name = payload.get("user_name")
        role = payload.get("role")

        if not all([email, user_id, user_name, role]):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token payload")

        return email, user_id, user_name, role
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")

def hash_password_with_salt(password: str, salt: str = None) -> str:
    """
    Bam mat khau voi salt neu co.

    Tra ve:
        str: Mat khau da bam.
    """
    if salt:
        # Use the provided salt directly
        salted_password = password + salt
        return pwd_context.hash(salted_password)
    return pwd_context.hash(password)

def verify_password_with_salt(password: str, hashed_password: str, salt: str = None) -> bool:
    """
    Xac minh mat khau voi salt neu co.

    Tra ve:
        bool: True neu khop, False neu sai.
    """
    if salt:
        # Use the provided salt directly
        salted_password = password + salt
        return pwd_context.verify(salted_password, hashed_password)
    return pwd_context.verify(password, hashed_password)

def is_token_expired(token: str) -> bool:
    """
    Kiem tra token da het han hay chua ma khong raise.

    Tra ve:
        bool: True neu het han, False neu con han.
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM], options={"verify_exp": False})
        exp = payload.get("exp")
        if exp:
            return datetime.fromtimestamp(exp, tz=timezone.utc) < datetime.now(timezone.utc)
        return True
    except JWTError:
        return True

def get_token_expiry_time(token: str) -> Optional[datetime]:
    """
    Lay thoi gian het han cua token.

    Tra ve:
        datetime | None: Thoi gian het han hoac None.
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM], options={"verify_exp": False})
        exp = payload.get("exp")
        if exp:
            return datetime.fromtimestamp(exp, tz=timezone.utc)
        return None
    except JWTError:
        return None
