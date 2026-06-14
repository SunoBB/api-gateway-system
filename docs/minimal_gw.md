📦 api-gateway/                          # 🌐 BFF - GATEWAY (Port 8000)
│
├── app/
│   ├── __init__.py
│   ├── main.py                          # 🚀 Entry point - FastAPI app
│   │
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py                    # Settings từ .env
│   │   └── logger.py                    # Logging setup
│   │
│   ├── middleware/
│   │   ├── __init__.py
│   │   ├── rate_limiter.py              # Rate limiting
│   │   ├── sanitizer.py                 # SanitizeInterceptor (XSS, SQL injection)
│   │   └── request_logger.py            # Log requests
│   │
│   └── services/
│       ├── __init__.py
│       └── proxy.py                     # Proxy logic - forward tới backend
│
├── docker/
│   ├── Dockerfile                       # Docker image
│   └── docker-compose.yml               # Chạy gateway + backend
│
├── scripts/
│   ├── start.sh                         # Start với Docker
│   └── test.sh                          # Test API
│
├── .env.example                         # Environment variables
├── .gitignore
├── requirements.txt                     # Dependencies
├── README.md
└── run.py                              # Start script (local dev)


# ==================== FLOW ====================

Client Request
    ↓
    GET /api/auth/v1/login
    ↓
Gateway (Port 8000)
    ├─ (1) CORS Middleware
    ├─ (2) Request Logger
    ├─ (3) Sanitize Input (XSS, SQL injection)
    ├─ (4) Rate Limiter
    ├─ (5) Parse URL & Headers
    ├─ (6) Forward → http://backend:8001/api/auth/v1/login
    └─ (7) Return Response
    ↓
Backend (Port 8001) - Your existing backend
    └─ app/modules/auth/controllers.py handles it
    ↓
Response → Gateway → Client


# ==================== DOCKER SETUP ====================

# Option 1: Gateway only (nếu backend chạy riêng)
docker-compose -f docker/docker-compose.gateway-only.yml up

# Option 2: Gateway + Backend cùng lúc (recommended)
docker-compose -f docker/docker-compose.yml up


# ==================== KEY FEATURES ====================

✅ Simple Proxy (không có business logic)
✅ Rate Limiting (100 req/min mỗi IP)
✅ Input Sanitization (chống XSS, SQL injection)
✅ CORS handling
✅ Request/Response logging
✅ Docker ready (chỉ cần docker-compose up)
✅ Health check endpoint