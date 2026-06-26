"""Custom user model with role-based access."""

from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
  """Extended user with role, profile image, and theme preference."""

  class Role(models.TextChoices):
    ADMIN = 'admin', 'Admin'
    KNOWLEDGE_MANAGER = 'knowledge_manager', 'Knowledge Manager'
    SUPPORT_STAFF = 'support_staff', 'Support Staff'
    EMPLOYEE = 'employee', 'Employee'

  class Theme(models.TextChoices):
    LIGHT = 'light', 'Light'
    DARK = 'dark', 'Dark'

  role = models.CharField(
    max_length=20,
    choices=Role.choices,
    default=Role.EMPLOYEE,
  )
  profile_image = models.ImageField(
    upload_to='profiles/',
    blank=True,
    null=True,
  )
  bio = models.TextField(blank=True)
  department = models.CharField(max_length=100, blank=True)
  theme_preference = models.CharField(
    max_length=10,
    choices=Theme.choices,
    default=Theme.DARK,
  )
  created_at = models.DateTimeField(auto_now_add=True)
  updated_at = models.DateTimeField(auto_now=True)

  class Meta:
    ordering = ['username']

  def __str__(self):
    return self.username

  @property
  def is_admin_role(self):
    return self.role == self.Role.ADMIN or self.is_superuser

  @property
  def is_knowledge_manager(self):
    return self.role in (self.Role.KNOWLEDGE_MANAGER, self.Role.ADMIN) or self.is_superuser

  @property
  def is_support_staff(self):
    return self.role in (
      self.Role.SUPPORT_STAFF,
      self.Role.KNOWLEDGE_MANAGER,
      self.Role.ADMIN,
    ) or self.is_superuser

  @property
  def display_role(self):
    return self.get_role_display()

  def get_avatar_url(self):
    """Return profile image URL or None for default avatar rendering."""
    if self.profile_image:
      return self.profile_image.url
    return None

  def get_initials(self):
    """Initials for default avatar badge."""
    if self.first_name and self.last_name:
      return f'{self.first_name[0]}{self.last_name[0]}'.upper()
    return self.username[:2].upper()
