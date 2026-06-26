"""Account views: registration, login, profile."""

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView, LogoutView, PasswordResetView
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.views.generic import CreateView, UpdateView

from accounts.forms import EmailOrUsernameAuthenticationForm, ProfileForm, RegistrationForm
from accounts.models import User
from auditlog.models import AuditLog
from auditlog.services import log_action


class CustomLoginView(LoginView):
  template_name = 'accounts/login.html'
  form_class = EmailOrUsernameAuthenticationForm
  redirect_authenticated_user = True

  def form_valid(self, form):
    response = super().form_valid(form)
    log_action(
      self.request.user, AuditLog.ActionType.LOGIN,
      f'{self.request.user.username} logged in',
      ip_address=self.request.META.get('REMOTE_ADDR'),
    )
    return response


class CustomLogoutView(LogoutView):
  next_page = reverse_lazy('accounts:login')


class RegisterView(CreateView):
  model = User
  form_class = RegistrationForm
  template_name = 'accounts/register.html'
  success_url = reverse_lazy('knowledge:home')

  def form_valid(self, form):
    response = super().form_valid(form)
    login(self.request, self.object)
    messages.success(self.request, 'Welcome! Your account has been created.')
    return response


class CustomPasswordResetView(PasswordResetView):
  template_name = 'accounts/password_reset.html'
  email_template_name = 'accounts/password_reset_email.html'
  subject_template_name = 'accounts/password_reset_subject.txt'
  success_url = reverse_lazy('accounts:password_reset_done')


class ProfileView(LoginRequiredMixin, UpdateView):
  model = User
  form_class = ProfileForm
  template_name = 'accounts/profile.html'
  success_url = reverse_lazy('accounts:profile')

  def get_object(self):
    return self.request.user

  def form_valid(self, form):
    messages.success(self.request, 'Profile updated successfully.')
    return super().form_valid(form)


@login_required
def user_management(request):
  """Admin-only user list and role management."""
  if not request.user.is_admin_role:
    messages.error(request, 'Access denied.')
    return redirect('knowledge:home')

  users = User.objects.all().order_by('-date_joined')

  if request.method == 'POST':
    user_id = request.POST.get('user_id')
    new_role = request.POST.get('role')
    try:
      target = User.objects.get(pk=user_id)
      if new_role in dict(User.Role.choices):
        old_role = target.role
        target.role = new_role
        target.save(update_fields=['role'])
        log_action(
          request.user, AuditLog.ActionType.ROLE_CHANGE,
          f'Changed {target.username} role from {old_role} to {new_role}',
          'User', target.pk,
        )
        messages.success(request, f'Updated role for {target.username}.')
    except User.DoesNotExist:
      messages.error(request, 'User not found.')
    return redirect('accounts:user_management')

  return render(request, 'accounts/user_management.html', {'users': users})


@login_required
@require_POST
def toggle_theme(request):
  """Toggle and persist theme preference in database."""
  user = request.user
  user.theme_preference = (
    User.Theme.DARK if user.theme_preference == User.Theme.LIGHT else User.Theme.LIGHT
  )
  user.save(update_fields=['theme_preference'])
  from django.http import JsonResponse
  return JsonResponse({'theme': user.theme_preference})
