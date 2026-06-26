"""REST API URL routing."""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from accounts.api import UserViewSet
from ai_assistant.api import ChatAPIView, ChatSessionViewSet, SearchAPIView
from analytics.api import AnalyticsAPIView
from knowledge.api import (
    ArticleViewSet,
    CategoryViewSet,
    FeedbackViewSet,
    TagViewSet,
)
from tickets.api import TicketViewSet

router = DefaultRouter()
router.register(r'articles', ArticleViewSet, basename='api-article')
router.register(r'categories', CategoryViewSet, basename='api-category')
router.register(r'tags', TagViewSet, basename='api-tag')
router.register(r'feedback', FeedbackViewSet, basename='api-feedback')
router.register(r'tickets', TicketViewSet, basename='api-ticket')
router.register(r'users', UserViewSet, basename='api-user')
router.register(r'chat-sessions', ChatSessionViewSet, basename='api-chat')

urlpatterns = [
    path('', include(router.urls)),
    path('search/', SearchAPIView.as_view(), name='api-search'),
    path('chat/', ChatAPIView.as_view(), name='api-chat'),
    path('analytics/', AnalyticsAPIView.as_view(), name='api-analytics'),
]
