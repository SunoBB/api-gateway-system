import time
from typing import Dict, Any
from datetime import datetime

def get_timestamp() -> str:
    """Get current timestamp"""
    return datetime.utcnow().isoformat()

def sanitize_headers(headers: Dict[str, str]) -> Dict[str, str]:
    """Remove sensitive headers"""
    sensitive = ['authorization', 'cookie', 'set-cookie']
    return {k: v for k, v in headers.items() if k.lower() not in sensitive}

def extract_client_info(request) -> Dict[str, Any]:
    """Extract client information from request"""
    return {
        "ip": request.client.host if request.client else "unknown",
        "user_agent": request.headers.get("user-agent", "unknown"),
        "method": request.method,
        "path": request.url.path
    }
