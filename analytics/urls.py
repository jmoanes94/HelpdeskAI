from django.urls import path

from analytics import views

app_name = 'analytics'

urlpatterns = [
  path('', views.StaffDashboardView.as_view(), name='staff_dashboard'),
  path('admin/', views.AdminDashboardView.as_view(), name='admin_dashboard'),
  path('knowledge-gaps/', views.KnowledgeGapView.as_view(), name='knowledge_gaps'),
]
