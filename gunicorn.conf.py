"""Gunicorn configuration for production deployment."""

import os

bind = f"0.0.0.0:{os.getenv('PORT', '8000')}"
workers = int(os.getenv('WEB_CONCURRENCY', '3'))
timeout = 120
accesslog = '-'
errorlog = '-'
