"""Real-time notification WebSocket consumer."""

import json

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer


class NotificationConsumer(AsyncWebsocketConsumer):
  """Push notifications to authenticated users in real time."""

  async def connect(self):
    user = self.scope['user']
    if user.is_anonymous:
      await self.close()
      return
    self.group_name = f'user_{user.id}'
    await self.channel_layer.group_add(self.group_name, self.channel_name)
    await self.accept()

  async def disconnect(self, close_code):
    if hasattr(self, 'group_name'):
      await self.channel_layer.group_discard(self.group_name, self.channel_name)

  async def receive(self, text_data):
    # Client can ping to keep alive
    data = json.loads(text_data)
    if data.get('type') == 'ping':
      await self.send(text_data=json.dumps({'type': 'pong'}))

  async def send_notification(self, event):
    """Handler for group_send from notification service."""
    await self.send(text_data=json.dumps({
      'type': 'notification',
      'title': event['title'],
      'message': event['message'],
      'link': event.get('link', ''),
      'notification_type': event.get('notification_type', 'system'),
    }))
