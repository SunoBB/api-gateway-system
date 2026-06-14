from typing import Optional, Dict, Any
import json
from asyncpg import Pool


async def log_activity(
    pool: Pool,
    user_id: str,
    action: str,
    metadata: Optional[Dict[str, Any]] = None,
) -> None:
    """
    Ghi nhan hanh dong nguoi dung, uu tien ban ghi moi nhat theo (user_id, action).

    DB co trigger xoa ban ghi cu cung (user_id, action) truoc khi insert,
    vi vay chi can INSERT don gian, khong can ON CONFLICT.

    Tra ve:
        None
    """
    async with pool.acquire() as conn:
        await conn.execute(
            """
            INSERT INTO activity_logs (user_id, action, metadata, created_at)
            VALUES ($1, $2, $3, NOW())
            """,
            user_id,
            action,
            json.dumps(metadata) if metadata is not None else None,
        )


async def get_recent_activities(
    pool: Pool,
    user_id: Optional[str] = None,
    limit: int = 10,
):
    """
    Lay danh sach hoat dong gan day, loc theo user neu duoc cung cap.

    Tra ve:
        list[dict]: Danh sach hoat dong da chuyen thanh dict.
    """
    async with pool.acquire() as conn:
        if user_id:
            rows = await conn.fetch(
                """
                SELECT id, user_id, action, metadata, created_at
                FROM activity_logs
                WHERE user_id = $1
                ORDER BY created_at DESC
                LIMIT $2
                """,
                user_id,
                limit,
            )
        else:
            rows = await conn.fetch(
                """
                SELECT id, user_id, action, metadata, created_at
                FROM activity_logs
                ORDER BY created_at DESC
                LIMIT $1
                """,
                limit,
            )
        return [dict(r) for r in rows]
