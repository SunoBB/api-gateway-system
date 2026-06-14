from asyncpg import Pool
from app.core.logger import logger
from typing import Optional
from uuid import UUID
from app.modules.auth.schemas import UserBase


class AccountRepository:
    def __init__(self, pool: Pool):
        self.pool = pool

    async def find_user_by_email_or_username(
        self, email: str, username: str
    ) -> UserBase:
        try:
            async with self.pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    SELECT u.*, r.name AS role_name
                    FROM users u
                    LEFT JOIN user_roles ur ON ur.user_id = u.id
                    LEFT JOIN roles r ON r.id = ur.role_id
                    WHERE u.email = $1 OR u.user_name = $2
                    """,
                    email,
                    username,
                )
                if not row:
                    return None
                return UserBase(**dict(row))
        except Exception as e:
            logger.error(f"Database error in find_user_by_email_or_username: {e}")
            return None

    async def create_user(
        self,
        username: str,
        email: str,
        password: str,
        phone_number: str,
        ip: str,
        secret_key: str,
        salt: str,
    ) -> UserBase:
        try:
            async with self.pool.acquire() as conn:
                async with conn.transaction():
                    row = await conn.fetchrow(
                        """
                        WITH new_user AS (
                            INSERT INTO users (user_name, email, password, phone_number, ip, secret_key, salt)
                            VALUES ($1, $2, $3, $4, $5, $6, $7)
                            RETURNING id, user_name, email, phone_number, password, created_at, is_locked, locked_at, lock_reason, unlocked_at, unlock_reason, updated_at, secret_key, salt
                        ),
                        user_role AS (
                            INSERT INTO user_roles (user_id, role_id)
                            SELECT new_user.id, r.id
                            FROM new_user, roles r
                            WHERE r.name = 'user'
                        )
                        SELECT 
                            new_user.id, new_user.user_name, new_user.email, new_user.password, 
                            new_user.phone_number, new_user.created_at, new_user.is_locked,
                            new_user.locked_at, new_user.lock_reason, new_user.unlocked_at,
                            new_user.unlock_reason, new_user.updated_at,
                            r.name AS role_name
                        FROM new_user
                        JOIN roles r ON r.name = 'user'
                        """,
                        username,
                        email,
                        password,
                        phone_number,
                        ip,
                        secret_key,
                        salt,
                    )
                    return UserBase(**dict(row)) if row else None
        except Exception as e:
            logger.error(f"Database error in create_user: {e}")
            return None

    async def find_user_by_email(self, email: str) -> UserBase:
        try:
            async with self.pool.acquire() as conn:
                row = await conn.fetchrow("SELECT * FROM users WHERE email = $1", email)
                return UserBase(**dict(row)) if row else None
        except Exception as e:
            logger.error(f"Database error in find_user_by_email: {e}")
            return None

    async def store_reset_token(self, user_id, reset_token: str) -> bool:
        try:
            async with self.pool.acquire() as conn:
                await conn.execute(
                    """
                    INSERT INTO password_reset_tokens 
                    (user_id, token, expires_at)
                    VALUES ($1, $2, NOW() + INTERVAL '1 hour')
                    """,
                    user_id,
                    reset_token,
                )
                return True
        except Exception as e:
            logger.error(f"Database error in store_reset_token: {e}")
            return False
    async def get_user_refresh_token(self, user_id: str) -> dict:
        """Get user's refresh token info if valid"""
        try:
            async with self.pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    SELECT refresh_token, expires_at FROM user_tokens 
                    WHERE user_id = $1 AND expires_at > NOW()
                    """,
                    user_id
                )
                
                return dict(row) if row else None
        except Exception as e:
            logger.error(f"Error getting user refresh token: {e}")
            return None

    async def update_access_token(self, user_id: str, new_access_token: str) -> bool:
        """Update only the access token for a user"""
        try:
            async with self.pool.acquire() as conn:
                await conn.execute(
                    """
                    UPDATE user_tokens 
                    SET access_token = $2, created_at = NOW()
                    WHERE user_id = $1
                    """,
                    user_id, new_access_token
                )
                return True
        except Exception as e:
            logger.error(f"Error updating access token: {e}")
            return False

    async def find_user_by_username(self, username: str) -> UserBase:
        try:
            async with self.pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                SELECT u.*, r.name AS role_name
                FROM users u
                LEFT JOIN user_roles ur ON ur.user_id = u.id
                LEFT JOIN roles r ON r.id = ur.role_id
                WHERE u.user_name = $1
                """,
                    username,
                )
                return UserBase(**dict(row)) if row else None
        except Exception as e:
            logger.error(f"Database error in find_user_by_username: {e}")
            return None

    async def blacklist_token(self, token: str) -> bool:
        try:
            async with self.pool.acquire() as conn:
                await conn.execute(
                    """
                    INSERT INTO blacklisted_tokens (token, blacklisted_at)
                    VALUES ($1, NOW())
                    """,
                    token,
                )
                return True
        except Exception as e:
            logger.error(f"Database error in blacklist_token: {e}")
            return False

    async def is_token_blacklisted(self, token: str) -> bool:
        try:
            async with self.pool.acquire() as conn:
                return await conn.fetchval(
                    "SELECT EXISTS(SELECT 1 FROM blacklisted_tokens WHERE token = $1)",
                    token,
                )
        except Exception as e:
            logger.error(f"Database error in is_token_blacklisted: {e}")
            return False

    async def find_user_by_id(self, user_id) -> UserBase:
        try:
            async with self.pool.acquire() as conn:
                row = await conn.fetchrow("SELECT * FROM users WHERE id = $1", user_id)
                return UserBase(**dict(row)) if row else None
        except Exception as e:
            logger.error(f"Database error in find_user_by_id: {e}")
            return None

    async def check_refresh_token(self, token: str) -> bool:
        try:
            async with self.pool.acquire() as conn:
                # Check if token is blacklisted
                return await conn.fetchval(
                    "SELECT EXISTS(SELECT 1 FROM blacklisted_tokens WHERE token = $1)",
                    token,
                )
        except Exception as e:
            logger.error(f"Database error in check_refresh_token: {e}")
            return False

    async def get_user_by_email(self, email: str) -> Optional[UserBase]:
        query = """
            SELECT 
                u.id, u.user_name, u.email, u.password, u.phone_number, u.created_at,
                r.name AS role_name
            FROM users u
            JOIN user_roles ur ON ur.user_id = u.id
            JOIN roles r ON r.id = ur.role_id
            WHERE u.email = $1
        """
        row = await self.pool.fetchrow(query, email)
        return UserBase(**dict(row)) if row else None

    async def get_user_by_id(self, user_id: UUID) -> Optional[UserBase]:
        try:
            async with self.pool.acquire() as conn:
                query = """
                    SELECT 
                        u.id, u.user_name, u.email, u.password, u.salt, u.phone_number, u.created_at,
                        u.is_locked, u.locked_at, u.lock_reason, u.unlocked_at, u.unlock_reason,
                        r.name AS role_name
                    FROM users u
                    JOIN user_roles ur ON ur.user_id = u.id
                    JOIN roles r ON r.id = ur.role_id
                    WHERE u.id = $1
                """
                row = await conn.fetchrow(query, user_id)
                if not row:
                    return None
                return UserBase(**dict(row))
        except Exception as e:
            logger.error(f"Database error in get_user_by_id: {e}")
            return None

    async def store_user_tokens(self, user_id: str, access_token: str, refresh_token: str) -> bool:
        """Store user tokens in database"""
        try:
            async with self.pool.acquire() as conn:
                await conn.execute(
                    """
                    INSERT INTO user_tokens (user_id, access_token, refresh_token, created_at, expires_at)
                    VALUES ($1, $2, $3, NOW(), NOW() + INTERVAL '30 days')
                    ON CONFLICT (user_id) 
                    DO UPDATE SET 
                        access_token = EXCLUDED.access_token,
                        refresh_token = EXCLUDED.refresh_token,
                        created_at = NOW(),
                        expires_at = NOW() + INTERVAL '30 days'
                    """,
                    user_id, access_token, refresh_token
                )
                return True
        except Exception as e:
            logger.error(f"Error storing user tokens: {e}")
            return False

    async def remove_user_tokens(self, user_id: str) -> bool:
        """Remove user tokens from database"""
        try:
            async with self.pool.acquire() as conn:
                await conn.execute(
                    "DELETE FROM user_tokens WHERE user_id = $1",
                    user_id
                )
                return True
        except Exception as e:
            logger.error(f"Error removing user tokens: {e}")
            return False

    async def verify_refresh_token(self, refresh_token: str) -> dict:
        """Verify refresh token and return user data"""
        try:
            async with self.pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    SELECT ut.user_id::text AS user_id, u.email, u.user_name, r.name as role
                    FROM user_tokens ut
                    JOIN users u ON ut.user_id::uuid = u.id
                    JOIN user_roles ur ON u.id = ur.user_id
                    JOIN roles r ON ur.role_id = r.id
                    WHERE ut.refresh_token = $1 AND ut.expires_at > NOW()
                    """,
                    refresh_token
                )
                
                return dict(row) if row else None
        except Exception as e:
            logger.error(f"Error verifying refresh token: {e}")
            return None

    async def generate_and_store_otp(self, user_id: str) -> str:
        """Generate and store OTP for password reset"""
        import random
        otp = str(random.randint(100000, 999999))
        
        try:
            async with self.pool.acquire() as conn:
                await conn.execute(
                    """
                    INSERT INTO user_otps (user_id, otp, created_at, expires_at)
                    VALUES ($1, $2, NOW(), NOW() + INTERVAL '5 minutes')
                    ON CONFLICT (user_id)
                    DO UPDATE SET 
                        otp = EXCLUDED.otp,
                        created_at = NOW(),
                        expires_at = NOW() + INTERVAL '5 minutes'
                    """,
                    user_id, otp
                )
                return otp
        except Exception as e:
            logger.error(f"Error storing OTP: {e}")
            return None

    async def verify_otp(self, user_id: str, otp: str) -> bool:
        """Verify OTP for password reset"""
        try:
            async with self.pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    SELECT otp FROM user_otps 
                    WHERE user_id = $1 AND expires_at > NOW()
                    """,
                    user_id
                )
                
                if row and row['otp'] == otp:
                    # Delete OTP after successful verification
                    await conn.execute(
                        "DELETE FROM user_otps WHERE user_id = $1",
                        user_id
                    )
                    return True
                return False
        except Exception as e:
            logger.error(f"Error verifying OTP: {e}")
            return False

    async def update_user_password(self, user_id: str, hashed_password: str, salt: str) -> bool:
        """Update user password"""
        try:
            async with self.pool.acquire() as conn:
                await conn.execute(
                    """
                    UPDATE users 
                    SET password = $2, salt = $3, updated_at = NOW()
                    WHERE id = $1::uuid
                    """,
                    user_id, hashed_password, salt
                )
                return True
        except Exception as e:
            logger.error(f"Error updating user password: {e}")
            return False

    async def update_user_secret_key(self, user_id: str, secret_key: str) -> bool:
        """Update user secret key"""
        try:
            async with self.pool.acquire() as conn:
                await conn.execute(
                    """
                    UPDATE users 
                    SET secret_key = $2, updated_at = NOW()
                    WHERE id = $1::uuid
                    """,
                    user_id, secret_key
                )
                return True
        except Exception as e:
            logger.error(f"Error updating user secret key: {e}")
            return False

    async def is_token_valid(self, user_id: str, access_token: str) -> bool:
        """Check if access token is valid and exists in database"""
        try:
            async with self.pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    SELECT access_token FROM user_tokens 
                    WHERE user_id = $1::uuid AND expires_at > NOW()
                    """,
                    user_id
                )
                
                return row is not None and row['access_token'] == access_token
        except Exception as e:
            logger.error(f"Error validating token: {e}")
            return False
