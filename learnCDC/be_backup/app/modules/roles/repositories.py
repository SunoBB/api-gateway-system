from asyncpg import Pool
from app.core.logger import logger
from typing import Optional, List, Dict, Any
from uuid import UUID
from datetime import datetime


class RoleRepository:
    def __init__(self, pool: Pool):
        self.pool = pool

    async def create_role(self, role_data) -> Dict[str, Any]:
        """Create a new role"""
        try:
            async with self.pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    INSERT INTO roles (name)
                    VALUES ($1)
                    RETURNING id, name, created_at
                    """,
                    role_data.name
                )
                return dict(row) if row else None
        except Exception as e:
            logger.error(f"Error creating role: {e}")
            return None

    async def get_role_by_id(self, role_id: UUID) -> Optional[Dict[str, Any]]:
        """Get role by ID"""
        try:
            async with self.pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    SELECT id, name, created_at
                    FROM roles
                    WHERE id = $1
                    """,
                    role_id
                )
                return dict(row) if row else None
        except Exception as e:
            logger.error(f"Error getting role by ID: {e}")
            return None

    async def get_role_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        """Get role by name"""
        try:
            async with self.pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    SELECT id, name, created_at
                    FROM roles
                    WHERE name = $1
                    """,
                    name
                )
                return dict(row) if row else None
        except Exception as e:
            logger.error(f"Error getting role by name: {e}")
            return None

    async def get_roles(self, page: int = 1, limit: int = 10) -> List[Dict[str, Any]]:
        """Get roles with pagination"""
        try:
            async with self.pool.acquire() as conn:
                offset = (page - 1) * limit
                
                rows = await conn.fetch(
                    """
                    SELECT id, name, created_at
                    FROM roles
                    ORDER BY name ASC
                    LIMIT $1 OFFSET $2
                    """,
                    limit, offset
                )
                return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"Error getting roles: {e}")
            return []

    async def get_role_count(self) -> int:
        """Get total count of roles"""
        try:
            async with self.pool.acquire() as conn:
                count = await conn.fetchval("SELECT COUNT(*) FROM roles")
                return count or 0
        except Exception as e:
            logger.error(f"Error getting role count: {e}")
            return 0

    async def update_role(self, role_id: UUID, update_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Update role"""
        try:
            async with self.pool.acquire() as conn:
                # Build dynamic update query
                set_clauses = []
                params = []
                param_count = 0

                for field, value in update_data.items():
                    if value is not None:
                        param_count += 1
                        set_clauses.append(f"{field} = ${param_count}")
                        params.append(value)

                if not set_clauses:
                    return None

                # Add role_id for WHERE clause
                param_count += 1
                params.append(role_id)

                query = f"""
                    UPDATE roles 
                    SET {', '.join(set_clauses)}
                    WHERE id = ${param_count}
                    RETURNING id, name, created_at
                """

                row = await conn.fetchrow(query, *params)
                return dict(row) if row else None
        except Exception as e:
            logger.error(f"Error updating role: {e}")
            return None

    async def delete_role(self, role_id: UUID) -> bool:
        """Delete role"""
        try:
            async with self.pool.acquire() as conn:
                result = await conn.execute(
                    "DELETE FROM roles WHERE id = $1",
                    role_id
                )
                return result == "DELETE 1"
        except Exception as e:
            logger.error(f"Error deleting role: {e}")
            return False

    async def assign_role_to_user(self, user_role_data) -> Dict[str, Any]:
        """Assign role to user, enforcing single-role per user.

        This will REMOVE all existing roles for the user and insert the provided role.
        """
        try:
            async with self.pool.acquire() as conn:
                async with conn.transaction():
                    # Remove any existing roles for this user to enforce single-role
                    await conn.execute(
                        "DELETE FROM user_roles WHERE user_id = $1",
                        user_role_data.user_id,
                    )

                    # Insert the new role
                    row = await conn.fetchrow(
                        """
                        INSERT INTO user_roles (user_id, role_id)
                        VALUES ($1, $2)
                        RETURNING user_id, role_id, created_at
                        """,
                        user_role_data.user_id,
                        user_role_data.role_id,
                    )

                    if row:
                        # Get role details
                        role_row = await conn.fetchrow(
                            "SELECT id, name, created_at FROM roles WHERE id = $1",
                            user_role_data.role_id,
                        )

                        result = dict(row)
                        result["role"] = dict(role_row) if role_row else None
                        return result

                    return None
        except Exception as e:
            logger.error(f"Error assigning role to user: {e}")
            return None

    async def remove_role_from_user(self, user_id: UUID, role_id: UUID) -> bool:
        """Remove role from user"""
        try:
            async with self.pool.acquire() as conn:
                result = await conn.execute(
                    """
                    DELETE FROM user_roles 
                    WHERE user_id = $1 AND role_id = $2
                    """,
                    user_id, role_id
                )
                return result == "DELETE 1"
        except Exception as e:
            logger.error(f"Error removing role from user: {e}")
            return False

    async def check_user_role(self, user_id: UUID, role_id: UUID) -> bool:
        """Check if user has specific role"""
        try:
            async with self.pool.acquire() as conn:
                exists = await conn.fetchval(
                    """
                    SELECT EXISTS(
                        SELECT 1 FROM user_roles 
                        WHERE user_id = $1 AND role_id = $2
                    )
                    """,
                    user_id, role_id
                )
                return exists or False
        except Exception as e:
            logger.error(f"Error checking user role: {e}")
            return False

    async def get_user_roles(self, user_id: UUID) -> List[Dict[str, Any]]:
        """Get all roles for a user"""
        try:
            async with self.pool.acquire() as conn:
                rows = await conn.fetch(
                    """
                    SELECT ur.user_id, ur.role_id, ur.created_at,
                           r.name, r.created_at as role_created_at
                    FROM user_roles ur
                    JOIN roles r ON ur.role_id = r.id
                    WHERE ur.user_id = $1
                    ORDER BY r.name ASC
                    """,
                    user_id
                )
                
                result = []
                for row in rows:
                    user_role_data = {
                        "user_id": row["user_id"],
                        "role_id": row["role_id"],
                        "created_at": row["created_at"],
                        "role": {
                            "id": row["role_id"],
                            "name": row["name"],
                            "created_at": row["role_created_at"]
                        }
                    }
                    result.append(user_role_data)
                
                return result
        except Exception as e:
            logger.error(f"Error getting user roles: {e}")
            return []

    async def get_role_users(self, role_id: UUID, page: int = 1, limit: int = 10) -> List[Dict[str, Any]]:
        """Get users with specific role"""
        try:
            async with self.pool.acquire() as conn:
                offset = (page - 1) * limit
                
                rows = await conn.fetch(
                    """
                    SELECT u.id, u.email, u.full_name, u.created_at,
                           ur.created_at as role_assigned_at
                    FROM user_roles ur
                    JOIN users u ON ur.user_id = u.id
                    WHERE ur.role_id = $1 AND u.deleted_at IS NULL
                    ORDER BY ur.created_at DESC
                    LIMIT $2 OFFSET $3
                    """,
                    role_id, limit, offset
                )
                return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"Error getting role users: {e}")
            return []

    async def get_role_user_count(self, role_id: UUID) -> int:
        """Get count of users with specific role"""
        try:
            async with self.pool.acquire() as conn:
                count = await conn.fetchval(
                    """
                    SELECT COUNT(*) 
                    FROM user_roles ur
                    JOIN users u ON ur.user_id = u.id
                    WHERE ur.role_id = $1 AND u.deleted_at IS NULL
                    """,
                    role_id
                )
                return count or 0
        except Exception as e:
            logger.error(f"Error getting role user count: {e}")
            return 0

    async def get_users_with_role(self, role_id: UUID) -> List[Dict[str, Any]]:
        """Get all users with specific role (for checking if role is in use)"""
        try:
            async with self.pool.acquire() as conn:
                rows = await conn.fetch(
                    """
                    SELECT u.id, u.email, u.full_name
                    FROM user_roles ur
                    JOIN users u ON ur.user_id = u.id
                    WHERE ur.role_id = $1 AND u.deleted_at IS NULL
                    LIMIT 1
                    """,
                    role_id
                )
                return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"Error getting users with role: {e}")
            return []

    async def cleanup_invalid_user_roles(self) -> int:
        """Remove user roles for deleted users"""
        try:
            async with self.pool.acquire() as conn:
                result = await conn.execute(
                    """
                    DELETE FROM user_roles 
                    WHERE user_id IN (
                        SELECT id FROM users WHERE deleted_at IS NOT NULL
                    )
                    """
                )
                # Extract the number from result string like "DELETE 3"
                return int(result.split()[-1]) if result.startswith("DELETE") else 0
        except Exception as e:
            logger.error(f"Error cleaning up invalid user roles: {e}")
            return 0
