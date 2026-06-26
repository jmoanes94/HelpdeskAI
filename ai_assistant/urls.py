"""AI assistant URL routes."""

from django.urls import path

from ai_assistant import views

app_name = 'ai_assistant'

urlpatterns = [
  path('', views.chat_page, name='chat'),
  path('session/<int:pk>/', views.chat_session_detail, name='chat_session'),
  path('support-request/', views.support_request_view, name='support_request'),
  path('api/chat/', views.chat_api, name='chat_api'),
  path('api/create-ticket/', views.create_ticket_from_chat, name='create_ticket_from_chat'),
  path('history/', views.search_history_view, name='search_history'),
]
