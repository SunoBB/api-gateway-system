import re
from app.core.exceptions import ConflictException

def validate_password_strength(password: str):
    if len(password) < 8:
        raise ConflictException("Password must be at least 8 characters")
    if not re.search(r"[A-Z]", password):
        raise ConflictException("Password must contain uppercase letter")
    if not re.search(r"[a-z]", password):
        raise ConflictException("Password must contain lowercase letter")
    if not re.search(r"\d", password):
        raise ConflictException("Password must contain digit")
