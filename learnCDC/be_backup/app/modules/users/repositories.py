from datetime import datetime
from typing import List, Optional
from uuid import UUID
from asyncpg import Pool, Record
from loguru import logger

from app.core.security import hash_password_with_salt
from app.core.utils import generate_secret_key
from app.modules.users.schemas import UpdateUserRequest, UserResponse, UserEntity


class UserRepository:
    def __init__(self, pool: Pool):
        self.pool = pool

    async def get_total_users(self) -> int:
        try:
            async with self.pool.acquire() as conn:
                return await conn.fetchval("SELECT COUNT(*) FROM users")
        except Exception as e:
            logger.error(f"Error getting total users: {str(e)}")
            raise e

    async def get_user_by_phone_number(self, phone_number: str) -> Optional[Record]:
        async with self.pool.acquire() as conn:
            return await conn.fetchrow(
                "SELECT * FROM users WHERE phone_number = $1", phone_number
            )

    async def get_user_by_user_name(self, user_name: str) -> Optional[Record]:
        async with self.pool.acquire() as conn:
            return await conn.fetchrow(
                "SELECT * FROM users WHERE user_name = $1", user_name
            )

    async def get_users(
        self,
        page: int,
        size: int,
        user_name: str = None,
        email: str = None,
        created_at: datetime = None,
    ) -> List[UserResponse]:
        try:
            async with self.pool.acquire() as conn:
                query = "SELECT u.*, r.name as role_name FROM users u JOIN user_roles ur ON u.id = ur.user_id JOIN roles r ON ur.role_id = r.id"
                conditions = []
                params = []
                param_index = 1

                if user_name is not None:
                    conditions.append(f"u.user_name ILIKE ${param_index}")
                    params.append(f"%{user_name}%")
                    param_index += 1

                if email is not None:
                    conditions.append(f"u.email ILIKE ${param_index}")
                    params.append(f"%{email}%")
                    param_index += 1

                if created_at is not None:
                    conditions.append(f"Date(u.created_at) = ${param_index}")
                    params.append(created_at)
                    param_index += 1

                if conditions:
                    query += " WHERE " + " AND ".join(conditions)

                query += (
                    " ORDER BY created_at DESC LIMIT $"
                    + str(param_index)
                    + " OFFSET $"
                    + str(param_index + 1)
                )
                params.extend([size, (page - 1) * size])

                users = await conn.fetch(query, *params)
                return [UserResponse.model_validate(dict(user)) for user in users]
        except Exception as e:
            logger.error(f"Error getting users: {str(e)}")
            raise e

    async def get_user_by_id(self, user_id: str) -> Optional[Record]:
        async with self.pool.acquire() as conn:
            return await conn.fetchrow(
                """
                SELECT *, r.name as role_name
                FROM users u
                JOIN user_roles ur ON u.id = ur.user_id
                JOIN roles r ON ur.role_id = r.id
                WHERE u.id = $1""",
                user_id,
            )

    async def get_user_by_email(self, email: str) -> Optional[Record]:
        async with self.pool.acquire() as conn:
            return await conn.fetchrow("SELECT * FROM users WHERE email = $1", email)

    async def create_user(
        self,
        user_name: str,
        email: str,
        password: str,
        phone_number: Optional[str],
        role: str,
    ) -> Record:
        key_salt = generate_secret_key()
        async with self.pool.acquire() as conn:
            return await conn.fetchrow(
                """
                INSERT INTO users (
                    user_name, email, password_hash, phone_number, role, salt
                ) VALUES ($1, $2, $3, $4, $5)
                RETURNING *
                """,
                user_name,
                email,
                hash_password_with_salt(password, key_salt),
                phone_number,
                role,
                key_salt,
            )

    async def update_user(
        self, user_id: str, update_fields: List[str], update_values: List
    ) -> Record:
        async with self.pool.acquire() as conn:
            query = f"""
                UPDATE users
                SET {', '.join(update_fields)}
                WHERE id = ${len(update_values) + 1}
                RETURNING *
            """
            return await conn.fetchrow(query, *update_values, user_id)

    async def update_user_detail(self, request_data: UpdateUserRequest) -> Record:
        async with self.pool.acquire() as conn:
            async with conn.transaction():
                async with conn.transaction():
                    fields = []
                    values = []
                    idx = 1
                    # 1. Update users
                    if request_data.user_name is not None:
                        fields.append(f"user_name = ${idx}")
                        values.append(request_data.user_name)
                        idx += 1
                    if request_data.email is not None:
                        fields.append(f"email = ${idx}")
                        values.append(request_data.email)
                        idx += 1
                    if request_data.phone_number is not None:
                        fields.append(f"phone_number = ${idx}")
                        values.append(request_data.phone_number)
                        idx += 1
                    if request_data.secret_key is not None:
                        fields.append(f"secret_key = ${idx}")
                        values.append(request_data.secret_key)
                        idx += 1
                    if request_data.is_locked is not None:
                        fields.append(f"is_locked = ${idx}")
                        values.append(request_data.is_locked)
                        idx += 1
                    if fields:
                        set_clause = "updated_at = NOW(), " + ", ".join(fields)
                    else:
                        set_clause = "updated_at = NOW()"
                    values.append(request_data.id)
                    user_record = await conn.fetchrow(
                        f"UPDATE users SET {set_clause} WHERE id = ${idx} RETURNING *",
                        *values,
                    )

                    # 2. Update role in user_roles (enforce single-role per user)
                    if request_data.role is not None:
                        # Delete all existing roles for this user
                        await conn.execute(
                            "DELETE FROM user_roles WHERE user_id = $1",
                            request_data.id,
                        )
                        # Insert the new role by role name
                        insert_role_sql = """
                            INSERT INTO user_roles (user_id, role_id)
                            VALUES (
                                $1,
                                (SELECT id FROM roles WHERE name = $2)
                            )
                            RETURNING *
                        """
                        user_record = await conn.fetchrow(
                            insert_role_sql, request_data.id, request_data.role
                        )


                    return user_record

    async def delete_users(self, user_ids: List[UUID]) -> None:
        async with self.pool.acquire() as conn:
            return await conn.execute(
                "DELETE FROM users WHERE id = ANY($1) RETURNING *", user_ids
            )
