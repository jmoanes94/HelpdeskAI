"""Ticket REST API."""

from rest_framework import serializers, viewsets
from rest_framework.permissions import IsAuthenticated

from tickets.models import Ticket


class TicketSerializer(serializers.ModelSerializer):
  created_by_name = serializers.CharField(source='created_by.username', read_only=True)

  class Meta:
    model = Ticket
    fields = [
      'id', 'title', 'description', 'status', 'priority',
      'created_by', 'created_by_name', 'assigned_staff',
      'related_articles', 'created_at', 'updated_at',
    ]
    read_only_fields = ['created_by', 'created_at', 'updated_at']

  def create(self, validated_data):
    validated_data['created_by'] = self.context['request'].user
    return super().create(validated_data)


class TicketViewSet(viewsets.ModelViewSet):
  serializer_class = TicketSerializer
  permission_classes = [IsAuthenticated]

  def get_queryset(self):
    user = self.request.user
    if user.is_support_staff:
      return Ticket.objects.select_related('created_by', 'assigned_staff')
    return Ticket.objects.filter(created_by=user)
