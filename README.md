# Independent Microservices Architecture

Each service is **completely independent** and can run anywhere.

## 📦 Structure

```
.
├── gateway-standalone/           # Port 8000 (Standalone)
│   └── Routes to external services
│
├── auth-service-independent/     # Port 8001 (Can deploy anywhere)
│   └── Own database, own repo
│
├── user-service-independent/     # Port 8002 (Can deploy anywhere)
│   └── Own database, own repo
│
├── product-service-independent/  # Port 8003 (Can deploy anywhere)
│   └── Own database, own repo
│
└── order-service-independent/    # Port 8004 (Can deploy anywhere)
    └── Own database, own repo
```

## 🚀 Quick Start

### Option 1: Run all together (Development)
```bash
# Install dependencies
./install-all.sh

# Start all services
./run-all.sh

# Test
./test-flow.sh

# Stop
./stop-all.sh
```

### Option 2: Run separately (Production)
```bash
# Terminal 1 - Auth Service
cd auth-service-independent
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8001

# Terminal 2 - User Service
cd user-service-independent
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8002

# Terminal 3 - Product Service
cd product-service-independent
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8003

# Terminal 4 - Order Service
cd order-service-independent
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8004

# Terminal 5 - Gateway
cd gateway-standalone
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000
```

## 🌐 Deployment Scenarios

### Scenario 1: All on localhost (Development)
```bash
# Gateway .env
AUTH_SERVICE_URL=http://localhost:8001
USER_SERVICE_URL=http://localhost:8002
PRODUCT_SERVICE_URL=http://localhost:8003
ORDER_SERVICE_URL=http://localhost:8004
```

### Scenario 2: Different servers (Production)
```bash
# Gateway .env
AUTH_SERVICE_URL=http://auth-server.company.com:8001
USER_SERVICE_URL=http://user-server.company.com:8002
PRODUCT_SERVICE_URL=http://product-server.company.com:8003
ORDER_SERVICE_URL=http://order-server.company.com:8004
```

### Scenario 3: Cloud services
```bash
# Gateway .env
AUTH_SERVICE_URL=http://auth-service.us-east-1.compute.amazonaws.com
USER_SERVICE_URL=http://user-service.europe-west1.compute.googleapis.com
PRODUCT_SERVICE_URL=http://product-api.azurewebsites.net
ORDER_SERVICE_URL=http://orders.heroku.com
```

### Scenario 4: Docker network
```bash
# Gateway .env
AUTH_SERVICE_URL=http://auth-container:8001
USER_SERVICE_URL=http://user-container:8002
PRODUCT_SERVICE_URL=http://product-container:8003
ORDER_SERVICE_URL=http://order-container:8004
```

## 📡 API Usage

All requests go through Gateway (port 8000):

```bash
# 1. Register
curl -X POST http://localhost:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "Test1234",
    "full_name": "Test User"
  }'

# Response: {"access_token": "...", "token_type": "bearer"}
TOKEN="<your_token>"

# 2. Create product
curl -X POST http://localhost:8000/api/products/ \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Laptop",
    "description": "Gaming laptop",
    "price": 1500.00,
    "stock": 10
  }'

# 3. List products
curl -X GET http://localhost:8000/api/products/ \
  -H "Authorization: Bearer $TOKEN"

# 4. Create user
curl -X POST http://localhost:8000/api/users/ \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "newuser@example.com",
    "full_name": "New User"
  }'

# 5. Create order
curl -X POST http://localhost:8000/api/orders/ \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"total": 1500.00}'
```

## 🎯 Key Benefits

✅ **Completely Independent** - Each service has its own:
- Repository
- Database
- Dependencies
- Deployment

✅ **Deploy Anywhere** - Services can run on:
- Same machine (localhost)
- Different servers
- Different cloud providers
- Docker containers
- Kubernetes pods

✅ **Technology Freedom** - Each service can use:
- Different languages (Python, Node, Go, Java)
- Different databases (PostgreSQL, MySQL, MongoDB)
- Different frameworks

✅ **Gateway Flexibility** - Gateway just needs:
- Service URLs (configurable)
- No knowledge of internal implementation

## 🔧 Configuration

Each service is configured via:

1. **Environment variables**
2. **.env file**
3. **Command line arguments**

Example for Gateway:
```bash
# Method 1: .env file
AUTH_SERVICE_URL=http://auth.example.com

# Method 2: Environment variable
export AUTH_SERVICE_URL=http://auth.example.com

# Method 3: Docker
docker run -e AUTH_SERVICE_URL=http://auth.example.com gateway
```

## 📊 Service Ports

| Service | Port | Direct URL | Via Gateway |
|---------|------|------------|-------------|
| Gateway | 8000 | - | - |
| Auth | 8001 | http://localhost:8001 | http://localhost:8000/api/auth/* |
| Users | 8002 | http://localhost:8002 | http://localhost:8000/api/users/* |
| Products | 8003 | http://localhost:8003 | http://localhost:8000/api/products/* |
| Orders | 8004 | http://localhost:8004 | http://localhost:8000/api/orders/* |

## 🚢 Deployment Example

```bash
# Deploy Auth to Server 1
ssh server1
cd auth-service-independent
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8001

# Deploy Products to Server 2
ssh server2
cd product-service-independent
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8003

# Deploy Gateway to Server 3
ssh server3
cd gateway-standalone
# Configure .env to point to Server 1 and Server 2
AUTH_SERVICE_URL=http://server1.com:8001
PRODUCT_SERVICE_URL=http://server2.com:8003
uvicorn main:app --host 0.0.0.0 --port 8000
```

## 💡 Best Practices

1. **Each service in separate Git repo**
2. **Use environment variables for configuration**
3. **Implement health checks** (/health endpoint)
4. **Use service discovery** (Consul, Eureka) in production
5. **Add API versioning** (/v1/, /v2/)
6. **Implement circuit breakers**
7. **Add monitoring** (Prometheus, Grafana)
8. **Use message queues** for async communication
