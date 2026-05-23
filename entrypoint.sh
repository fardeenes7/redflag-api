#!/usr/bin/env bash
# entrypoint.sh — Wait for DB, run migrations, collect static, then exec CMD
set -e

echo "⏳ Waiting for database..."

# Wait for PostgreSQL to be ready
until pg_isready -h "${DB_HOST:-db}" -p "${DB_PORT:-5432}" -U "${DB_USER:-postgres}" > /dev/null 2>&1; do
  echo "  → Postgres is unavailable — sleeping 2s"
  sleep 2
done

echo "✅ Database is up."

echo "📦 Running migrations..."
python manage.py migrate --noinput

echo "📂 Collecting static files..."
python manage.py collectstatic --noinput --clear 2>/dev/null || python manage.py collectstatic --noinput

echo "🚀 Starting server..."
exec "$@"
