"""Allow login with username or email address."""

from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend
from django.db.models import Q


class EmailOrUsernameBackend(ModelBackend):
  """Authenticate using either username or email (case-insensitive)."""

  def authenticate(self, request, username=None, password=None, **kwargs):
    User = get_user_model()
    login_value = username or kwargs.get(User.USERNAME_FIELD)
    if not login_value or password is None:
      return None

    user = User.objects.filter(
      Q(username__iexact=login_value) | Q(email__iexact=login_value),
    ).first()
    if user is None:
      return None
    if user.check_password(password) and self.user_can_authenticate(user):
      return user
    return None
