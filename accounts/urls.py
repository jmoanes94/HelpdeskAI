"""Account URL routes."""

from django.contrib.auth import views as auth_views
from django.urls import path

from accounts import views

app_name = 'accounts'

urlpatterns = [
  path('login/', views.CustomLoginView.as_view(), name='login'),
  path('logout/', views.CustomLogoutView.as_view(), name='logout'),
  path('register/', views.RegisterView.as_view(), name='register'),
  path('profile/', views.ProfileView.as_view(), name='profile'),
  path('users/', views.user_management, name='user_management'),
  path('theme/toggle/', views.toggle_theme, name='toggle_theme'),
  path('password-reset/', views.CustomPasswordResetView.as_view(), name='password_reset'),
  path(
    'password-reset/done/',
    auth_views.PasswordResetDoneView.as_view(
      template_name='accounts/password_reset_done.html',
    ),
    name='password_reset_done',
  ),
  path(
    'reset/<uidb64>/<token>/',
    auth_views.PasswordResetConfirmView.as_view(
      template_name='accounts/password_reset_confirm.html',
      success_url='/accounts/login/',
    ),
    name='password_reset_confirm',
  ),
  path(
    'reset/done/',
    auth_views.PasswordResetCompleteView.as_view(
      template_name='accounts/password_reset_complete.html',
    ),
    name='password_reset_complete',
  ),
]
