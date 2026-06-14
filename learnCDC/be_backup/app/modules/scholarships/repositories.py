from asyncpg import Pool
from app.core.logger import logger
from typing import Optional, List, Dict, Any, Tuple
from uuid import UUID
from datetime import date, datetime
from app.modules.scholarships.schemas import ScholarshipBase, ScholarshipFilter


class ScholarshipRepository:
    def __init__(self, pool: Pool):
        self.pool = pool

    async def create_scholarship(self, scholarship_data: ScholarshipBase, user_id: UUID) -> Dict[str, Any]:
        """Create a new scholarship"""
        try:
            async with self.pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    INSERT INTO scholarships (
                        title, description, location, country, 
                        degree, major, requirements, benefits, 
                        application_url, deadline, is_active, user_id
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12)
                    RETURNING id, title, description, location, country, degree, major,
                             requirements, benefits, application_url, deadline, is_active,
                             created_at, updated_at, user_id
                    """,
                    scholarship_data.title,
                    scholarship_data.description,
                    scholarship_data.location,
                    scholarship_data.country,
                    scholarship_data.degree,
                    scholarship_data.major,
                    scholarship_data.requirements,
                    scholarship_data.benefits,
                    scholarship_data.application_url,
                    scholarship_data.deadline,
                    scholarship_data.is_active,
                    user_id,
                )
                return dict(row) if row else None
        except Exception as e:
            logger.error(f"Error creating scholarship: {e}")
            return None

    async def get_scholarship_by_id(self, scholarship_id: UUID) -> Optional[Dict[str, Any]]:
        """Get scholarship by ID"""
        try:
            async with self.pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    SELECT s.*, 
                           COUNT(DISTINCT a.id) as application_count,
                           COUNT(DISTINCT f.user_id) as favorite_count
                    FROM scholarships s
                    LEFT JOIN applications a ON s.id = a.scholarship_id AND a.deleted_at IS NULL
                    LEFT JOIN favorites f ON s.id = f.scholarship_id
                    WHERE s.id = $1 AND s.deleted_at IS NULL
                    GROUP BY s.id
                    """,
                    scholarship_id
                )
                return dict(row) if row else None
        except Exception as e:
            logger.error(f"Error getting scholarship by ID: {e}")
            return None

    async def get_scholarships(
        self, 
        filters: ScholarshipFilter = None,
        page: int = 1, 
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Get scholarships with filters and pagination"""
        try:
            async with self.pool.acquire() as conn:
                conditions = ["s.deleted_at IS NULL"]
                params = []
                param_count = 0

                if filters:
                    if filters.title:
                        param_count += 1
                        conditions.append(f"s.title ILIKE ${param_count}")
                        params.append(f"%{filters.title}%")
                    
                    if filters.country:
                        param_count += 1
                        conditions.append(f"s.country ILIKE ${param_count}")
                        params.append(f"%{filters.country}%")
                    
                    if filters.degree:
                        param_count += 1
                        conditions.append(f"s.degree ILIKE ${param_count}")
                        params.append(f"%{filters.degree}%")
                    
                    if filters.major:
                        param_count += 1
                        conditions.append(f"s.major ILIKE ${param_count}")
                        params.append(f"%{filters.major}%")
                    
                    if filters.is_active is not None:
                        param_count += 1
                        conditions.append(f"s.is_active = ${param_count}")
                        params.append(filters.is_active)
                    
                    if filters.deadline_before:
                        param_count += 1
                        conditions.append(f"s.deadline <= ${param_count}")
                        params.append(filters.deadline_before)
                    
                    if filters.deadline_after:
                        param_count += 1
                        conditions.append(f"s.deadline >= ${param_count}")
                        params.append(filters.deadline_after)

                where_clause = " AND ".join(conditions)
                offset = (page - 1) * limit

                param_count += 1
                limit_param = param_count
                param_count += 1
                offset_param = param_count

                params.extend([limit, offset])

                query = f"""
                    SELECT s.*, 
                           COUNT(DISTINCT a.id) as application_count,
                           COUNT(DISTINCT f.user_id) as favorite_count
                    FROM scholarships s
                    LEFT JOIN applications a ON s.id = a.scholarship_id AND a.deleted_at IS NULL
                    LEFT JOIN favorites f ON s.id = f.scholarship_id
                    WHERE {where_clause}
                    GROUP BY s.id
                    ORDER BY s.created_at DESC
                    LIMIT ${limit_param} OFFSET ${offset_param}
                """

                rows = await conn.fetch(query, *params)
                return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"Error getting scholarships: {e}")
            return []
        
    async def _list_applications_for_scholarship(
        self,
        user_id: UUID,
        scholarship_id: UUID,
        *,
        app_status: str | None = None,  # 'pending' | 'accepted' | 'rejected' | ...
        app_q: str | None = None,       # tìm theo note/ghi chú nếu có, hoặc bỏ qua
        app_page: int = 1,
        app_size: int = 10,
        app_order: str = "DESC",
    ) -> Tuple[List[Dict[str, Any]], int]:
        """List applications for a scholarship owned by user_id (with pagination)."""
        offset = (max(app_page, 1) - 1) * max(app_size, 1)
        order_sql = "DESC" if str(app_order).upper() == "DESC" else "ASC"

        filters = [
            "ap.deleted_at IS NULL",
            "ap.scholarship_id = $1",
            "s.user_id = $2"
        ]
        args = [scholarship_id, user_id]
        argi = 3

        if app_status:
            filters.append(f"ap.status = ${argi}")
            args.append(app_status); argi += 1

        # Nếu muốn cho phép search theo ghi chú/trường nào đó trong applications, thay ap.note bằng field thực tế
        if app_q:
            filters.append(f"(ap.note ILIKE ${argi} OR ap.status ILIKE ${argi})")
            args.append(f"%{app_q}%"); argi += 1

        where_sql = " AND ".join(filters)

        try:
            async with self.pool.acquire() as conn:
                total = await conn.fetchval(
                    f"""
                    SELECT COUNT(*)
                    FROM applications ap
                    JOIN scholarships s ON s.id = ap.scholarship_id
                    WHERE {where_sql}
                    """,
                    *args
                ) or 0

                rows = await conn.fetch(
                    f"""
                    SELECT
                        ap.id,
                        ap.user_id,
                        ap.scholarship_id,
                        ap.status,
                        ap.created_at,
                        ap.updated_at
                        -- thêm các cột khác nếu cần, ví dụ: ap.cv_document_id
                    FROM applications ap
                    JOIN scholarships s ON s.id = ap.scholarship_id
                    WHERE {where_sql}
                    ORDER BY ap.created_at {order_sql}
                    LIMIT {max(app_size,1)} OFFSET {offset}
                    """,
                    *args
                )
                return [dict(r) for r in rows], int(total)
        except Exception as e:
            logger.error(f"Error listing applications for scholarship: {e}")
            return [], 0
    async def get_my_scholarships(
            self, 
            user_id: UUID, 
            scholarship_id: UUID | None = None,
            *, 
            filter_status: str | None = None,
            q: str | None = None,
            page: int = 1, 
            size: int = 10, 
            order: str = "DESC"
        ) -> dict | tuple[list[dict], int]:
            """
            Get scholarship(s) created by a specific user.
            If scholarship_id is provided, returns a single scholarship dict.
            If scholarship_id is None, returns a tuple of (scholarships_list, total_count).
            """
            
            # Base filters and arguments
            filters = ["s.user_id = $1"]
            args = [user_id]
            argi = 2
            
            # If getting specific scholarship by ID
            if scholarship_id is not None:
                filters.append(f"s.id = ${argi}")
                args.append(scholarship_id)
                argi += 1
                
                # Get single scholarship with detailed stats
                row = await self.pool.fetchrow(
                    """
                    SELECT s.*,
                        COALESCE(a.count_all, 0) AS applications_count,
                        COALESCE(a.count_pending, 0) AS pending_count,
                        COALESCE(a.count_accepted, 0) AS accepted_count,
                        COALESCE(a.count_rejected, 0) AS rejected_count
                    FROM scholarships s
                    LEFT JOIN LATERAL (
                        SELECT COUNT(*) AS count_all,
                            COUNT(*) FILTER (WHERE status='pending') AS count_pending,
                            COUNT(*) FILTER (WHERE status='accepted') AS count_accepted,
                            COUNT(*) FILTER (WHERE status='rejected') AS count_rejected
                        FROM applications ap
                        WHERE ap.scholarship_id = s.id
                    ) a ON TRUE
                    WHERE s.user_id = $1 AND s.id = $2
                    """,
                    user_id, scholarship_id
                )
                return dict(row) if row else None
            
            # Getting list of scholarships with pagination and filters
            else:
                # Add additional filters for list view
                if filter_status:
                    filters.append(f"s.status = ${argi}")
                    args.append(filter_status)
                    argi += 1
                if q:
                    filters.append(f"(s.title ILIKE ${argi} OR s.organization_name ILIKE ${argi})")
                    args.append(f"%{q}%")
                    argi += 1
                
                where_sql = " AND ".join(filters)
                offset = (max(page, 1) - 1) * max(size, 1)
                order_sql = "DESC" if str(order).upper() == "DESC" else "ASC"
                
                # Get total count
                total = await self.pool.fetchval(
                    f"SELECT COUNT(*) FROM scholarships s WHERE {where_sql}", 
                    *args
                )
                
                # Get scholarships list with basic stats
                query = f"""
                SELECT s.*, 
                    COALESCE(a.count_all, 0) AS applications_count,
                    COALESCE(a.count_pending, 0) AS pending_count
                FROM scholarships s
                LEFT JOIN LATERAL (
                    SELECT COUNT(*) AS count_all,
                        COUNT(*) FILTER (WHERE status='pending') AS count_pending
                    FROM applications ap
                    WHERE ap.scholarship_id = s.id
                ) a ON TRUE
                WHERE {where_sql}
                ORDER BY s.created_at {order_sql}
                LIMIT {max(size,1)} OFFSET {offset}
                """
                
                rows = await self.pool.fetch(query, *args)
                # debug
                logger.debug(f"SQL: \n {query}")
                return [dict(r) for r in rows], int(total)

    async def update_scholarship(
        self, 
        scholarship_id: UUID, 
        update_data: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Update scholarship"""
        try:
            async with self.pool.acquire() as conn:
                # Build dynamic update query
                set_clauses = []
                params = []
                param_count = 0

                for key, value in update_data.items():
                    if value is not None:
                        param_count += 1
                        set_clauses.append(f"{key} = ${param_count}")
                        params.append(value)

                if not set_clauses:
                    return None

                param_count += 1
                params.append(scholarship_id)

                query = f"""
                    UPDATE scholarships 
                    SET {', '.join(set_clauses)}, updated_at = NOW()
                    WHERE id = ${param_count} AND deleted_at IS NULL
                    RETURNING id, title, description, location, country, degree, major,
                             requirements, benefits, application_url, deadline, is_active,
                             created_at, updated_at
                """

                row = await conn.fetchrow(query, *params)
                return dict(row) if row else None
        except Exception as e:
            logger.error(f"Error updating scholarship: {e}")
            return None

    async def delete_scholarship(self, scholarship_id: UUID) -> bool:
        """Soft delete scholarship"""
        try:
            async with self.pool.acquire() as conn:
                result = await conn.execute(
                    """
                    UPDATE scholarships 
                    SET deleted_at = NOW() 
                    WHERE id = $1 AND deleted_at IS NULL
                    """,
                    scholarship_id
                )
                return result == "UPDATE 1"
        except Exception as e:
            logger.error(f"Error deleting scholarship: {e}")
            return False

    async def get_scholarship_count(self, filters: ScholarshipFilter = None) -> int:
        """Get total count of scholarships"""
        try:
            async with self.pool.acquire() as conn:
                conditions = ["deleted_at IS NULL"]
                params = []
                param_count = 0

                if filters:
                    if filters.title:
                        param_count += 1
                        conditions.append(f"title ILIKE ${param_count}")
                        params.append(f"%{filters.title}%")
                    
                    if filters.country:
                        param_count += 1
                        conditions.append(f"country ILIKE ${param_count}")
                        params.append(f"%{filters.country}%")
                    
                    if filters.degree:
                        param_count += 1
                        conditions.append(f"degree ILIKE ${param_count}")
                        params.append(f"%{filters.degree}%")
                    
                    if filters.major:
                        param_count += 1
                        conditions.append(f"major ILIKE ${param_count}")
                        params.append(f"%{filters.major}%")
                    
                    if filters.is_active is not None:
                        param_count += 1
                        conditions.append(f"is_active = ${param_count}")
                        params.append(filters.is_active)

                where_clause = " AND ".join(conditions)
                query = f"SELECT COUNT(*) FROM scholarships WHERE {where_clause}"

                count = await conn.fetchval(query, *params)
                return count or 0
        except Exception as e:
            logger.error(f"Error getting scholarship count: {e}")
            return 0

    async def get_expiring_scholarships(self, days: int = 7) -> List[Dict[str, Any]]:
        """Get scholarships expiring within specified days"""
        try:
            async with self.pool.acquire() as conn:
                rows = await conn.fetch(
                    """
                    SELECT *
                    FROM scholarships 
                    WHERE deleted_at IS NULL 
                      AND is_active = true 
                      AND (deadline AT TIME ZONE 'Asia/Ho_Chi_Minh')::date
                          BETWEEN (NOW() AT TIME ZONE 'Asia/Ho_Chi_Minh')::date
                              AND ((NOW() AT TIME ZONE 'Asia/Ho_Chi_Minh')::date + INTERVAL '%s days')
                    ORDER BY deadline ASC
                    """,
                    days
                )
                return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"Error getting expiring scholarships: {e}")
            return []
