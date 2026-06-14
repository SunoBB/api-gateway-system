from typing import Optional, Dict
from fastapi import Request, status
from jose import ExpiredSignatureError, JWTError

from app.core.exceptions import raise_authentication_failed_error
from app.core.security import verify_token

AUTHENTICATION_FAILED_MSG = "Authentication failed"
INSUFFICIENT_PERMISSIONS_MSG = "Insufficient permissions"
TOKEN_EXPIRED_MSG = "Token has expired"
INVALID_TOKEN_MSG = "Invalid authentication token"
INTERNAL_SERVER_ERROR_MSG = "Internal server error while processing authentication"

class AuthGuard:
    def __init__(self, required_roles: Optional[list[str]] = None):
        self.required_roles = required_roles or []

    async def __call__(self, request: Request) -> Dict:
        auth_header = request.headers.get("Authorization")

        if not auth_header or not auth_header.startswith("Bearer "):
            raise_authentication_failed_error(
                AUTHENTICATION_FAILED_MSG, "Authorization",
                {"context": "auth_guard", "value": request.client.host}
            )

        token = auth_header.split("Bearer ")[-1].strip()

        try:
            email, user_id, user_name, role = verify_token(token, "access")

            if self.required_roles and role not in self.required_roles:
                raise_authentication_failed_error(
                    INSUFFICIENT_PERMISSIONS_MSG, "Authorization",
                    {"context": "auth_guard", "value": request.client.host},
                    status_code=status.HTTP_403_FORBIDDEN
                )

            user_data = {
                "user_id": user_id,
                "email": email,
                "user_name": user_name,
                "role": role,
            }

            return user_data

        except ExpiredSignatureError:
            raise_authentication_failed_error(
                TOKEN_EXPIRED_MSG, "Authorization",
                {"context": "auth_guard", "value": request.client.host}
            )

        except JWTError:
            raise_authentication_failed_error(
                INVALID_TOKEN_MSG, "Authorization",
                {"context": "auth_guard", "value": request.client.host}
            )

        except Exception as e:
            raise_authentication_failed_error(
                INTERNAL_SERVER_ERROR_MSG, "Authorization",
                {"context": "auth_guard", "value": request.client.host}
            )
