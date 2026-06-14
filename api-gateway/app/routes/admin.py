from fastapi import APIRouter, Depends
from typing import Dict
from app.services import service_registry
from app.deps import require_admin

router = APIRouter(prefix="/admin", tags=["Admin"])

@router.get("/services")
async def list_services(admin: dict = Depends(require_admin)) -> Dict:
    """List all registered services"""
    return {
        "services": service_registry.get_all_services(),
        "total": len(service_registry.get_all_services())
    }

@router.post("/services/{service_name}")
async def register_service(
    service_name: str,
    url: str,
    admin: dict = Depends(require_admin)
):
    """Dynamically register a new service"""
    service_registry.register_service(service_name, url)
    return {
        "message": f"Service '{service_name}' registered",
        "service_name": service_name,
        "url": url
    }

@router.put("/services/{service_name}")
async def update_service(
    service_name: str,
    url: str,
    admin: dict = Depends(require_admin)
):
    """Update service URL"""
    service_registry.update_service(service_name, url)
    return {
        "message": f"Service '{service_name}' updated",
        "service_name": service_name,
        "url": url
    }

@router.delete("/services/{service_name}")
async def unregister_service(
    service_name: str,
    admin: dict = Depends(require_admin)
):
    """Remove service from registry"""
    service_registry.unregister_service(service_name)
    return {
        "message": f"Service '{service_name}' unregistered",
        "service_name": service_name
    }

@router.post("/services/{service_name}/enable")
async def enable_service(
    service_name: str,
    admin: dict = Depends(require_admin)
):
    """Enable a service"""
    service_registry.enable_service(service_name)
    return {
        "message": f"Service '{service_name}' enabled",
        "service_name": service_name
    }

@router.post("/services/{service_name}/disable")
async def disable_service(
    service_name: str,
    admin: dict = Depends(require_admin)
):
    """Disable a service"""
    service_registry.disable_service(service_name)
    return {
        "message": f"Service '{service_name}' disabled",
        "service_name": service_name
    }

@router.get("/health")
async def admin_health_check(admin: dict = Depends(require_admin)):
    """Detailed health check for all services"""
    health_status = await service_registry.check_all_health()
    services = service_registry.get_all_services()
    
    return {
        "gateway": "healthy",
        "services": services,
        "health_status": health_status,
        "total_services": len(services),
        "healthy_count": sum(1 for s in health_status.values() if s == "healthy"),
        "unhealthy_count": sum(1 for s in health_status.values() if s != "healthy")
    }
