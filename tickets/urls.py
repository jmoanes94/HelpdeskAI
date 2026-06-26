"""Ticket URL routes."""

from django.urls import path

from tickets import views

app_name = 'tickets'

urlpatterns = [
  path('', views.TicketListView.as_view(), name='list'),
  path('kanban/', views.kanban_board, name='kanban'),
  path('kanban/update/', views.kanban_update_status, name='kanban_update'),
  path('create/', views.TicketCreateView.as_view(), name='create'),
  path('contact/', views.contact_support, name='contact'),
  path('<int:pk>/', views.ticket_detail, name='detail'),
]
