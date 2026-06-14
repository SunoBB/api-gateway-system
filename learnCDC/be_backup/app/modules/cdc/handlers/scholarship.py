from app.core.cdc import CDCEvent, CDCHandler
from app.core.logger import logger


class ScholarshipCDCHandler(CDCHandler):
    """Handler for scholarship changes"""

    async def handle_create(self, event: CDCEvent) -> None:
        data = event.after or {}
        scholarship_id = data.get("id")
        logger.info(f"New scholarship created: {scholarship_id}")

    async def handle_update(self, event: CDCEvent) -> None:
        changed = event.get_changed_fields()
        scholarship_id = (event.after or {}).get("id")
        logger.info(
            f"Scholarship updated: {scholarship_id}, changed: {list(changed.keys())}"
        )

        if "deadline" in changed:
            old_deadline, new_deadline = changed["deadline"]
            logger.info(
                f"Deadline changed for {scholarship_id}: {old_deadline} -> {new_deadline}"
            )

        if "status" in changed:
            old_status, new_status = changed["status"]
            if new_status == "CLOSED":
                logger.info(f"Scholarship {scholarship_id} closed")

    async def handle_delete(self, event: CDCEvent) -> None:
        data = event.before or {}
        scholarship_id = data.get("id")
        logger.info(f"Scholarship deleted: {scholarship_id}")
