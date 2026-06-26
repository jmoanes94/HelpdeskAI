"""Audit logging helpers."""

from auditlog.models import AuditLog


def log_action(user, action, description, target_model='', target_id=None, ip_address=None):
  """Create an audit log entry."""
  return AuditLog.objects.create(
    user=user if user and user.is_authenticated else None,
    action=action,
    description=description,
    target_model=target_model,
    target_id=target_id,
    ip_address=ip_address,
  )
