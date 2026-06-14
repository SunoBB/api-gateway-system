import httpx
import asyncio
from fastapi.responses import JSONResponse, Response
from typing import Optional, Dict
from app.core import (
    settings, setup_logger,
    ServiceUnavailableException,
    ProxyTimeoutException
)
from app.services.registry import service_registry
from app.utils import get_timestamp

logger = setup_logger(__name__)

class ProxyService:
    """Advanced proxy service with retry logic"""
    
    def __init__(self):
        self.timeout = settings.PROXY_TIMEOUT
        self.max_retries = settings.PROXY_MAX_RETRIES
        self.retry_delay = settings.PROXY_RETRY_DELAY
    
    async def forward_request(
        self,
        service_name: str,
        path: str,
        method: str,
        headers: Dict[str, str],
        body: Optional[bytes] = None,
        params: Optional[dict] = None,
        user_context: Optional[dict] = None
    ) -> Response:
        """Forward request to target service"""
        service_url = service_registry.get_service_url(service_name)
        full_url = f"{service_url}{path}"
        
        forward_headers = self._prepare_headers(headers, user_context)
        forward_headers['X-Gateway-Timestamp'] = get_timestamp()
        forward_headers['X-Forwarded-For'] = headers.get('x-forwarded-for', '')
        
        logger.info(f"Proxying {method} {full_url}")
        
        # Retry logic
        for attempt in range(self.max_retries):
            try:
                return await self._make_request(
                    method, full_url, forward_headers, body, params
                )
            except httpx.TimeoutException:
                if attempt < self.max_retries - 1:
                    logger.warning(f"Timeout attempt {attempt + 1}, retrying...")
                    await asyncio.sleep(self.retry_delay * (attempt + 1))
                    continue
                else:
                    raise ProxyTimeoutException(service_name)
            except httpx.RequestError as e:
                logger.error(f"Request error: {str(e)}")
                raise ServiceUnavailableException(service_name, str(e))
        
        raise ProxyTimeoutException(service_name)
    
    async def _make_request(
        self, method: str, url: str, headers: Dict[str, str],
        body: Optional[bytes], params: Optional[dict]
    ) -> Response:
        """Make HTTP request to target service"""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.request(
                method=method,
                url=url,
                headers=headers,
                content=body,
                params=params,
                follow_redirects=True
            )
            
            content_type = response.headers.get("content-type", "")
            
            if "application/json" in content_type:
                try:
                    content = response.json()
                except:
                    content = {"data": response.text}
                
                return JSONResponse(
                    content=content,
                    status_code=response.status_code,
                    headers=dict(response.headers)
                )
            else:
                return Response(
                    content=response.content,
                    status_code=response.status_code,
                    headers=dict(response.headers),
                    media_type=content_type
                )
    
    def _prepare_headers(
        self, headers: Dict[str, str], user_context: Optional[dict]
    ) -> Dict[str, str]:
        """Prepare headers for forwarding"""
        skip_headers = {
            'host', 'content-length', 'connection',
            'keep-alive', 'transfer-encoding', 'upgrade'
        }
        
        forward_headers = {
            k: v for k, v in headers.items()
            if k.lower() not in skip_headers
        }
        
        if user_context:
            forward_headers['X-User-Id'] = str(user_context.get('user_id', ''))
            forward_headers['X-User-Email'] = str(user_context.get('sub', ''))
            forward_headers['X-User-Role'] = str(user_context.get('role', ''))
        
        forward_headers['X-Forwarded-By'] = 'API-Gateway'
        forward_headers['X-Gateway-Version'] = settings.VERSION
        
        return forward_headers

proxy_service = ProxyService()
