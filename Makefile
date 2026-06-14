.PHONY: build up down restart logs clean test

build:
	docker-compose build

up:
	docker-compose up -d

down:
	docker-compose down

restart:
	docker-compose restart

logs:
	docker-compose logs -f

logs-gateway:
	docker-compose logs -f gateway

logs-auth:
	docker-compose logs -f auth

logs-users:
	docker-compose logs -f users

logs-cron:
	docker-compose logs -f cron

clean:
	docker-compose down -v
	docker system prune -f

test:
	@echo "🧪 Testing all services..."
	@curl -s http://localhost:8000/health | python -m json.tool

test-register:
	@echo "📝 Testing user registration..."
	@curl -X POST http://localhost:8000/api/auth/register \
		-H "Content-Type: application/json" \
		-d '{"email":"test@example.com","password":"Test1234","full_name":"Test User"}' \
		| python -m json.tool

test-login:
	@echo "🔐 Testing login..."
	@curl -X POST http://localhost:8000/api/auth/login \
		-H "Content-Type: application/json" \
		-d '{"email":"test@example.com","password":"Test1234"}' \
		| python -m json.tool

test-full:
	@echo "🧪 Full integration test..."
	@echo "\n1️⃣ Register user..."
	@RESPONSE=$(curl -s -X POST http://localhost:8000/api/auth/register \
		-H "Content-Type: application/json" \
		-d '{"email":"testuser@example.com","password":"Test1234","full_name":"Test User"}'); \
	echo $RESPONSE | python -m json.tool; \
	TOKEN=$(echo $RESPONSE | python -c "import sys, json; print(json.load(sys.stdin)['data']['access_token'])"); \
	echo "\n2️⃣ Create user with token..."; \
	curl -s -X POST http://localhost:8000/api/users/ \
		-H "Authorization: Bearer $TOKEN" \
		-H "Content-Type: application/json" \
		-d '{"email":"newuser@example.com","full_name":"New User"}' \
		| python -m json.tool; \
	echo "\n3️⃣ List users..."; \
	curl -s -X GET http://localhost:8000/api/users/ \
		-H "Authorization: Bearer $TOKEN" \
		| python -m json.tool; \
	echo "\n4️⃣ List cron jobs..."; \
	curl -s -X GET http://localhost:8000/api/cron/jobs \
		-H "Authorization: Bearer $TOKEN" \
		| python -m json.tool
