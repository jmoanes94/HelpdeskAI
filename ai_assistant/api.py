"""AI assistant REST API."""

from rest_framework import serializers, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from ai_assistant.models import ChatMessage, ChatSession
from ai_assistant.services import generate_ai_answer
from analytics.services import track_search


class ChatMessageSerializer(serializers.ModelSerializer):
  class Meta:
    model = ChatMessage
    fields = ['id', 'role', 'content', 'sources', 'confidence', 'created_at']


class ChatSessionSerializer(serializers.ModelSerializer):
  messages = ChatMessageSerializer(many=True, read_only=True)

  class Meta:
    model = ChatSession
    fields = ['id', 'title', 'messages', 'created_at', 'updated_at']


class ChatSessionViewSet(viewsets.ReadOnlyModelViewSet):
  serializer_class = ChatSessionSerializer
  permission_classes = [IsAuthenticated]

  def get_queryset(self):
    return ChatSession.objects.filter(user=self.request.user).prefetch_related('messages')


class SearchAPIView(APIView):
  """RAG-powered semantic search endpoint."""

  def post(self, request):
    query = request.data.get('query', '').strip()
    if not query:
      return Response({'error': 'Query is required'}, status=400)

    user = request.user if request.user.is_authenticated else None
    result = generate_ai_answer(query, user=user)

    track_search(
      query, user,
      results_count=len(result['sources']),
      was_successful=result['found'],
    )

    return Response(result)


class ChatAPIView(APIView):
  """REST endpoint for AI chat (same as web chat API)."""

  def post(self, request):
    query = request.data.get('message', request.data.get('query', '')).strip()
    if not query:
      return Response({'error': 'Message is required'}, status=400)

    user = request.user if request.user.is_authenticated else None
    result = generate_ai_answer(query, user=user)

    track_search(
      query, user,
      results_count=len(result['sources']),
      was_successful=result['found'],
    )

    return Response(result)
