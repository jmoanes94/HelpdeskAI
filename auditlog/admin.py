from django.contrib import admin

from auditlog.models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
  list_display = ['user', 'action', 'description', 'created_at']
  list_filter = ['action', 'created_at']
  search_fields = ['description', 'user__username']
  readonly_fields = [
    'user', 'action', 'description', 'target_model',
    'target_id', 'ip_address', 'created_at',
  ]
