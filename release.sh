#!/usr/bin/env bash
# Run before the web process starts (Render pre-deploy / manual fix).
set -o errexit

python manage.py migrate --noinput

if [ "${RUN_SEED_DATA}" = "true" ]; then
  python manage.py seed_data
  python manage.py index_articles || true
fi
