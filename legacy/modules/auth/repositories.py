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
                        ),
                        new_wallet AS (
                            INSERT INTO wallets (user_id, balance, currency)
                            SELECT id, 0, 'VND'
                            FROM new_user
                            RETURNING id, user_id, balance, currency, created_at, updated_at
                        )
                        SELECT 
                            new_user.id, new_user.user_name, new_user.email, new_user.password, 
                            new_user.phone_number, new_user.created_at, new_user.is_locked,
                            new_user.locked_at, new_user.lock_reason, new_user.unlocked_at,
                            new_user.unlock_reason, new_user.updated_at,
                            r.name AS role_name,
                            w.id AS wallet_id, w.balance, w.currency
                        FROM new_user
                        JOIN roles r ON r.name = 'user'
                        JOIN new_wallet w ON w.user_id = new_user.id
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

    async def find_user_by_username(self, username: str) -> UserBase:
        try:
            async with self.pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                SELECT u.*, r.name AS role_name, w.balance
                FROM users u
                LEFT JOIN user_roles ur ON ur.user_id = u.id
                LEFT JOIN roles r ON r.id = ur.role_id
                LEFT JOIN wallets w ON w.user_id = u.id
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

    async def update_user_password(
        self, user_id: str, hashed_password: str, salt: str
    ) -> UserBase:
        try:
            async with self.pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    UPDATE users 
                    SET password = $1, 
                        salt = $2,
                        updated_at = NOW()
                    WHERE id = $3
                    RETURNING id, user_name, email, phone_number, password, salt
                    """,
                    hashed_password,
                    salt,
                    user_id,
                )
                return UserBase(**dict(row)) if row else None
        except Exception as e:
            logger.error(f"Database error in update_user_password: {e}")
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

    # async def get_all_users(
    #     self, page_number: int = 1, page_size: int = 10
    # ) -> tuple[list[UserBase], Pagination]:
    #     try:
    #         async with self.pool.acquire() as conn:
    #             total_rows = await conn.fetchval("SELECT COUNT(*) FROM users")
    #             offset = (page_number - 1) * page_size

    #             rows = await conn.fetch(
    #                 """
    #                 SELECT * FROM users
    #                 ORDER BY created_at DESC
    #                 LIMIT $1 OFFSET $2
    #             """,
    #                 page_size,
    #                 offset,
    #             )

    #             users = [UserBase(**dict(row)) for row in rows]
    #             pagination = Pagination(
    #                 total_rows=total_rows, page_number=page_number, page_size=page_size
    #             )

    #             return users, pagination
    #     except Exception as e:
    #         logger.error(f"Database error in get_all_users: {e}")
    #         return [], Pagination(
    #             total_rows=0, page_number=page_number, page_size=page_size
    #         )

    async def get_user_by_email(self, email: str) -> Optional[UserBase]:
        query = """
            SELECT 
                u.id, u.user_name, u.email, u.password, u.phone_number, u.created_at,
                r.name AS role_name,
                w.id AS wallet_id, w.balance, w.currency
            FROM users u
            JOIN user_roles ur ON ur.user_id = u.id
            JOIN roles r ON r.id = ur.role_id
            LEFT JOIN wallets w ON w.user_id = u.id
            WHERE u.email = $1
        """
        row = await self.pool.fetchrow(query, email)
        return UserBase(**dict(row)) if row else None

    async def get_user_by_id(self, user_id: UUID) -> Optional[UserBase]:
        try:
            async with self.pool.acquire() as conn:
                query = """
                    SELECT 
                        u.id, u.user_name, u.email, u.password, u.phone_number, u.created_at,
                        u.is_locked, u.locked_at, u.lock_reason, u.unlocked_at, u.unlock_reason,
                        r.name AS role_name,
                        w.id AS wallet_id, w.balance, w.currency
                    FROM users u
                    JOIN user_roles ur ON ur.user_id = u.id
                    JOIN roles r ON r.id = ur.role_id
                    LEFT JOIN wallets w ON w.user_id = u.id
                    WHERE u.id = $1
                """
                row = await conn.fetchrow(query, user_id)
                if not row:
                    return None
                return UserBase(**dict(row))
        except Exception as e:
            logger.error(f"Database error in get_user_by_id: {e}")
            return None

    async def update_user_secret_key(self, user_id: str, secret_key: str) -> bool:
        try:
            async with self.pool.acquire() as conn:
                await conn.execute(
                    "UPDATE users SET secret_key = $1 WHERE id = $2",
                    secret_key,
                    user_id,
                )
                return True
        except Exception as e:
            logger.error(f"Database error in update_user_secret_key: {e}")
            return False
