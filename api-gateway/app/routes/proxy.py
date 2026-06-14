from fastapi import APIRouter, Request, Depends
from app.services import proxy_service
from app.deps import get_current_user
from typing import Optional

router = APIRouter()

@router.api_route(
    "/api/{service_name}/{path:path}",
    methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS", "HEAD"]
)
async def dynamic_proxy(
    service_name: str,
    path: str,
    request: Request,
    current_user: Optional[dict] = Depends(get_current_user)
):
    """Dynamic proxy to any registered service"""
    body = await request.body()
    
    return await proxy_service.forward_request(
        service_name=service_name,
        path=f"/{path}",
        method=request.method,
        headers=dict(request.headers),
        body=body if body else None,
        params=dict(request.query_params),
        user_context=current_user
    )
