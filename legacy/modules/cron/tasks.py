from typing import Dict, Callable
from loguru import logger
import aiohttp
import json
from app.core.database import get_postgres

import asyncio
from datetime import datetime

# Registry of available tasks
TASK_REGISTRY: Dict[str, Callable] = {}


def register_task(task_type: str):
    """Decorator to register a task handler"""

    def decorator(func: Callable):
        TASK_REGISTRY[task_type] = func
        return func

    return decorator


def convert_timestamps(data: Dict) -> Dict:
    """Convert timestamp fields to datetime objects"""
    timestamp_fields = {
        "postingDate": "posting_date",
        "activeDatetime": "active_datetime",
        "effectiveDate": "effective_date",
    }

    for src, dest in timestamp_fields.items():
        if src in data:
            data[dest] = datetime.fromtimestamp(data[src] / 1000)
    return data


def convert_to_snake_case(data: Dict) -> Dict:
    """Convert camelCase fields to snake_case"""
    field_mapping = {
        "transactionNumber": "transaction_number",
        "accountName": "account_name",
        "receiverName": "receiver_name",
        "bankName": "bank_name",
        "isOnline": "is_online",
        "accountOwner": "account_owner",
        "receiverAccountNumber": "receiver_account_number",
    }

    result = {}
    for src, dest in field_mapping.items():
        result[dest] = data.get(src)

    # Add fields that don't need conversion
    for field in ["amount", "description", "type", "currency", "account"]:
        result[field] = data.get(field)

    # Add converted datetime fields
    for field in ["posting_date", "active_datetime", "effective_date"]:
        result[field] = data.get(field)

    return result


@register_task("change_status_pending_transaction")
async def change_status_pending_transaction():
    """Change status of transaction to pending"""
    try:
        logger.info("Starting change_status_transaction")
        pool = await get_postgres()
        async with pool.acquire() as conn:
            await conn.execute(
                """
                UPDATE transactions SET status = 'expired' WHERE status = 'pending'
                """
            )
    except Exception as e:
        logger.error(f"Error changing status of transaction: {e}")
        raise
