"""File upload validation helpers."""

import os

from django.conf import settings


def validate_attachment(file):
  """Validate file extension and size. Returns error message or None."""
  ext = os.path.splitext(file.name)[1].lower()
  if ext not in settings.ALLOWED_ATTACHMENT_EXTENSIONS:
    return f'File type {ext} is not allowed.'
  max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
  if file.size > max_bytes:
    return f'File exceeds {settings.MAX_UPLOAD_SIZE_MB}MB limit.'
  return None
