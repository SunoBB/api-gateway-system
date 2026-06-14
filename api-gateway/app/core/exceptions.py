from fastapi import HTTPException, status

class GatewayException(HTTPException):
    """Base gateway exception"""
    pass

class ServiceNotFoundException(GatewayException):
    def __init__(self, service_name: str):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Service '{service_name}' not found in registry"
        )

class ServiceUnavailableException(GatewayException):
    def __init__(self, service_name: str, reason: str = None):
        detail = f"Service '{service_name}' is unavailable"
        if reason:
            detail += f": {reason}"
        super().__init__(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=detail
        )

class RateLimitExceededException(GatewayException):
    def __init__(self, retry_after: int = 60):
        super().__init__(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Please try again later.",
            headers={"Retry-After": str(retry_after)}
        )

class UnauthorizedException(GatewayException):
    def __init__(self, detail: str = "Authentication required"):
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=detail,
            headers={"WWW-Authenticate": "Bearer"}
        )

class ForbiddenException(GatewayException):
    def __init__(self, detail: str = "Insufficient permissions"):
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=detail
        )

class ProxyTimeoutException(GatewayException):
    def __init__(self, service_name: str):
        super().__init__(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail=f"Timeout while connecting to '{service_name}'"
        )
