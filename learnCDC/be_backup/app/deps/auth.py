from typing import Optional, Dict
from fastapi import Request, status
from jose import ExpiredSignatureError, JWTError

from app.core.exceptions import raise_authentication_failed_error
from app.core.security import verify_token
from app.core.database import get_postgres
from app.modules.auth.repositories import AccountRepository
from app.core.logger import logger
from asyncpg import Pool

AUTHENTICATION_FAILED_MSG = "Authentication failed"
INSUFFICIENT_PERMISSIONS_MSG = "Insufficient permissions"
TOKEN_EXPIRED_MSG = "Token has expired"
INVALID_TOKEN_MSG = "Invalid authentication token"
INTERNAL_SERVER_ERROR_MSG = "Internal server error while processing authentication"

ROLE_LEVELS = {
    "user": 1,
    "mod": 2,
    "moderator": 2,
    "staff": 3,
    "admin": 4,
}


class AuthGuard:
    def __init__(self, required_roles: Optional[list[str]] = None):
        self.required_roles = required_roles or []

    async def __call__(self, request: Request) -> Optional[Dict]:
        auth_header = request.headers.get("Authorization")
        client_ip = request.client.host if request.client else "unknown"

        # Log authentication attempt
        logger.info(f"Authentication attempt from IP: {client_ip}")

        if not auth_header or not auth_header.startswith("Bearer "):
            logger.warning(f"Missing or invalid Authorization header from IP: {client_ip}")
            raise_authentication_failed_error(
                AUTHENTICATION_FAILED_MSG, "Authorization",
                {"context": "auth_guard", "value": client_ip, "error": "missing_header"}
            )

        token = ""
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header.split("Bearer ")[-1].strip()
        
        if not token:
            logger.warning(f"Empty token from IP: {client_ip}")
            raise_authentication_failed_error(
                AUTHENTICATION_FAILED_MSG, "Authorization",
                {"context": "auth_guard", "value": client_ip, "error": "empty_token"}
            )

        try:
            # First validate JWT token cryptographically
            logger.debug(f"Validating JWT token for IP: {client_ip}")
            email, user_id, user_name, role = verify_token(token, "access")
            logger.debug(f"JWT validation successful for user: {user_name} (ID: {user_id})")

            # Get database connection pool
            pool = getattr(request.app.state, "postgres_pool", None)
            if pool is None:
                logger.error("Database connection pool is not available or app state missing attribute")
                raise_authentication_failed_error(
                    INTERNAL_SERVER_ERROR_MSG, "Authorization",
                    {"context": "auth_guard", "value": client_ip, "error": "no_db_pool_or_no_app_state"}
                )

            # Create repository instance
            repository = AccountRepository(pool)

            
            # Check if token exists in database and is not expired
            logger.debug(f"Checking token validity in database for user: {user_id}")
            try:
                token_valid = await repository.is_token_valid(user_id, token)
                logger.debug(f"Database token validation result: {token_valid} for user: {user_id}")
                
                if not token_valid:
                    logger.warning(f"Token not found or expired in database for user: {user_id}")
                    raise_authentication_failed_error(
                        INVALID_TOKEN_MSG, "Authorization",
                        {"context": "auth_guard", "value": client_ip, "error": "token_not_in_db"}
                    )
            except Exception as db_error:
                logger.error(f"Database error during token validation: {str(db_error)}")
                raise_authentication_failed_error(
                    INTERNAL_SERVER_ERROR_MSG, "Authorization",
                    {"context": "auth_guard", "value": client_ip, "error": f"db_error: {str(db_error)}"}
                )

            # Check role permissions with hierarchy
            if self.required_roles:
                user_role = (role or "").lower()
                user_level = ROLE_LEVELS.get(user_role)

                # Map required roles to levels (support both list of roles and exact names)
                required_levels = [
                    ROLE_LEVELS.get((r or "").lower()) for r in self.required_roles
                ]
                # Filter out unknown roles (None)
                required_levels = [lvl for lvl in required_levels if lvl is not None]

                allowed = False
                if user_level is not None and required_levels:
                    # Policy: allow if user's role level >= minimum required level in list
                    # This keeps existing semantics but adds hierarchy (admin >= staff >= mod >= user)
                    min_required = min(required_levels)
                    allowed = user_level >= min_required
                else:
                    # Fallback to original exact match if levels are unknown
                    allowed = role in self.required_roles

                if not allowed:
                    logger.warning(
                        f"Insufficient permissions for user: {user_name}, role: {role}, required: {self.required_roles}"
                    )
                    raise_authentication_failed_error(
                        INSUFFICIENT_PERMISSIONS_MSG,
                        "Authorization",
                        {"context": "auth_guard", "value": client_ip, "error": "insufficient_permissions"},
                        status_code=status.HTTP_403_FORBIDDEN,
                    )

            user_data = {
                "user_id": user_id,
                "email": email,
                "user_name": user_name,
                "role": role,
            }

            logger.info(f"Authentication successful for user: {user_name} (ID: {user_id}) from IP: {client_ip}")
            return user_data

        except ExpiredSignatureError:
            logger.warning(f"Expired token from IP: {client_ip}")
            raise_authentication_failed_error(
                TOKEN_EXPIRED_MSG, "Authorization",
                {"context": "auth_guard", "value": client_ip, "error": "expired_signature"}
            )

        except JWTError as jwt_error:
            logger.warning(f"JWT error from IP: {client_ip}: {str(jwt_error)}")
            raise_authentication_failed_error(
                INVALID_TOKEN_MSG, "Authorization",
                {"context": "auth_guard", "value": client_ip, "error": f"jwt_error: {str(jwt_error)}"}
            )

        except Exception as e:
            logger.error(f"Unexpected error during authentication from IP: {client_ip}: {str(e)}")
            logger.exception("Full traceback:")
            raise_authentication_failed_error(
                INTERNAL_SERVER_ERROR_MSG, "Authorization",
                {"context": "auth_guard", "value": client_ip, "error": f"unexpected: {str(e)}"}
            )


async def verify_token_websocket(token: str) -> Optional[Dict]:
    """
    Verify JWT token for WebSocket connections
    Returns user data if valid, None if invalid
    """
    try:
        logger.debug("Verifying WebSocket token")
        
        # Validate JWT token cryptographically
        email, user_id, user_name, role = verify_token(token, "access")
        logger.debug(f"WebSocket JWT validation successful for user: {user_name}")
        
        # Get database connection
        from app.core.database import get_postgres_pool
        pool = await get_postgres_pool()
        repository = AccountRepository(pool)
        
        # Check if token exists in database and is not expired
        token_valid = await repository.is_token_valid(user_id, token)
        if not token_valid:
            logger.warning(f"WebSocket token not valid in database for user: {user_id}")
            return None
            
        logger.info(f"WebSocket authentication successful for user: {user_name}")
        return {
            "user_id": user_id,
            "email": email,
            "user_name": user_name,
            "full_name": user_name,  # Alias for consistency
            "role": role,
        }
        
    except (ExpiredSignatureError, JWTError) as e:
        logger.warning(f"WebSocket token validation failed: {str(e)}")
        return None
    except Exception as e:
        logger.error(f"Unexpected error in WebSocket token verification: {str(e)}")
        return None
