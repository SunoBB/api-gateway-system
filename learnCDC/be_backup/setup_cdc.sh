#!/bin/bash
set -e
echo "🚀 Setting up PostgreSQL for LISTEN/NOTIFY..."
docker compose up -d postgres
echo "✅ PostgreSQL is up."
echo "ℹ️ Schema + CDC triggers are auto-initialized on first boot via docker-entrypoint-initdb.d."
echo "ℹ️ If volume already exists, recreate it to run init scripts again:"
echo "   docker compose down -v && docker compose up -d postgres"
