from django.contrib import admin

from ai_assistant.models import AIQueryLog, ArticleEmbedding, ChatMessage, ChatSession, SearchHistory


@admin.register(SearchHistory)
class SearchHistoryAdmin(admin.ModelAdmin):
  list_display = ['query', 'user', 'results_count', 'was_successful', 'timestamp']
  list_filter = ['was_successful']


@admin.register(ArticleEmbedding)
class ArticleEmbeddingAdmin(admin.ModelAdmin):
  list_display = ['article', 'model_name', 'updated_at']


class ChatMessageInline(admin.TabularInline):
  model = ChatMessage
  extra = 0
  readonly_fields = ['role', 'content', 'confidence', 'created_at']


@admin.register(ChatSession)
class ChatSessionAdmin(admin.ModelAdmin):
  list_display = ['title', 'user', 'created_at', 'updated_at']
  inlines = [ChatMessageInline]


@admin.register(AIQueryLog)
class AIQueryLogAdmin(admin.ModelAdmin):
  list_display = ['query', 'user', 'model_used', 'tokens_used', 'confidence', 'created_at']
  readonly_fields = ['query', 'response_summary', 'model_used', 'tokens_used', 'created_at']
