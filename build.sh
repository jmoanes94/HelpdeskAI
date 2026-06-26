#!/usr/bin/env bash
# Render build script — installs deps, collects static files, runs migrations.
set -o errexit

pip install -r requirements.txt

python manage.py collectstatic --noinput
python manage.py migrate --noinput

# Set RUN_SEED_DATA=true in Render env for first deploy only (demo users/articles).
if [ "${RUN_SEED_DATA}" = "true" ]; then
  python manage.py seed_data
  python manage.py index_articles || true
fi
