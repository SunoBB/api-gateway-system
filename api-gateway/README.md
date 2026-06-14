# API Gateway

Production-ready API Gateway for microservices.

## Flow

```
Client → Gateway → Backend
  ↓         ↓         ↓
  |    (1) Route    |
  |    (2) Auth     |
  |    (3) Forward  |
  |    (4) Response |
```

## Quick Start

```bash
# Install
pip install -r requirements.txt

# Configure services in .env
SERVICE_AUTH_URL=http://localhost:8001/api/auth/v1

# Run
python main.py
```

## Features

- ✅ Request routing
- ✅ JWT authentication
- ✅ Rate limiting (100 req/min)
- ✅ Health checks
- ✅ Retry logic (3 attempts)
- ✅ Request/response logging
- ✅ CORS support

## Usage

```bash
# Login (via gateway)
curl -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"user_name":"xulor","password":"pass"}'

# Use token
curl http://localhost:8000/api/users/me \
  -H "Authorization: Bearer TOKEN"
```
