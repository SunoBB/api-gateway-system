.PHONY: install run dev test clean docker-build docker-run

install:
	pip install -r requirements.txt

run:
	uvicorn main:app --host 0.0.0.0 --port 8000

dev:
	uvicorn main:app --host 0.0.0.0 --port 8000 --reload

test:
	@echo "Testing Gateway..."
	@curl -s http://localhost:8000/ | python -m json.tool
	@echo "\nHealth check..."
	@curl -s http://localhost:8000/health | python -m json.tool

clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

docker-build:
	docker build -t api-gateway:latest .

docker-run:
	docker-compose up -d

docker-stop:
	docker-compose down

docker-logs:
	docker-compose logs -f gateway
