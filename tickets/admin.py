from django.contrib import admin

from tickets.models import Ticket, TicketAttachment, TicketComment


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
  list_display = ['pk', 'title', 'status', 'priority', 'created_by', 'assigned_staff', 'created_at']
  list_filter = ['status', 'priority']
  search_fields = ['title', 'description']


admin.site.register(TicketAttachment)
admin.site.register(TicketComment)
