from fastapi.middleware.cors import CORSMiddleware as FastAPICORS
from app.core import settings

def get_cors_config():
    return dict(
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=settings.CORS_ALLOW_CREDENTIALS,
        allow_methods=settings.CORS_ALLOW_METHODS,
        allow_headers=settings.CORS_ALLOW_HEADERS,
    )
