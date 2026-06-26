"""Audit log views."""

from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from auditlog.models import AuditLog


@login_required
def audit_log_list(request):
  """View audit logs (admin only)."""
  if not request.user.is_admin_role:
    return redirect('knowledge:home')
  logs = AuditLog.objects.select_related('user')[:100]
  return render(request, 'auditlog/list.html', {'logs': logs})
