from typing import Dict
import asyncio
import httpx
from app.core import settings, setup_logger, ServiceNotFoundException

logger = setup_logger(__name__)

class ServiceRegistry:
    """Service registry with health checking"""
    
    def __init__(self):
        self._services: Dict[str, Dict] = {}
        self._health_status: Dict[str, str] = {}
        self._load_from_config()
    
    def _load_from_config(self):
        """Load services from configuration"""
        for name, url in settings.SERVICES.items():
            override_url = settings.get_service_url(name)
            final_url = override_url or url
            
            self._services[name] = {
                "url": final_url,
                "enabled": True,
            }
            self._health_status[name] = "unknown"
            
            logger.info(f"Loaded service: {name} -> {final_url}")
    
    def get_service_url(self, service_name: str) -> str:
        """Get service URL by name"""
        if service_name not in self._services:
            raise ServiceNotFoundException(service_name)
        
        service = self._services[service_name]
        if not service["enabled"]:
            raise ServiceNotFoundException(f"{service_name} (disabled)")
        
        return service["url"]
    
    def register_service(self, name: str, url: str):
        """Dynamically register a new service"""
        self._services[name] = {"url": url, "enabled": True}
        self._health_status[name] = "unknown"
        logger.info(f"Service registered: {name} -> {url}")
    
    def get_all_services(self) -> Dict[str, Dict]:
        """Get all registered services"""
        return {
            name: {
                "url": info["url"],
                "enabled": info["enabled"],
                "health": self._health_status.get(name, "unknown")
            }
            for name, info in self._services.items()
        }
    
    async def check_health(self, service_name: str) -> str:
        """Check health of a single service"""
        try:
            url = self.get_service_url(service_name)
            async with httpx.AsyncClient(timeout=settings.HEALTH_CHECK_TIMEOUT) as client:
                response = await client.get(f"{url}/health")
                status = "healthy" if response.status_code == 200 else "unhealthy"
                self._health_status[service_name] = status
                return status
        except Exception as e:
            logger.warning(f"Health check failed for {service_name}: {str(e)}")
            self._health_status[service_name] = "unreachable"
            return "unreachable"
    
    async def check_all_health(self) -> Dict[str, str]:
        """Check health of all services"""
        tasks = [self.check_health(name) for name in self._services.keys()]
        await asyncio.gather(*tasks, return_exceptions=True)
        return self._health_status.copy()

service_registry = ServiceRegistry()
