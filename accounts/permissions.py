"""Role-based permission helpers and mixins."""

from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin


class AdminRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
  def test_func(self):
    return self.request.user.is_authenticated and self.request.user.is_admin_role


class KnowledgeManagerRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
  def test_func(self):
    return self.request.user.is_authenticated and self.request.user.is_knowledge_manager


class StaffRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
  def test_func(self):
    return self.request.user.is_authenticated and self.request.user.is_support_staff


def user_can_edit_article(user, article):
  if not user.is_authenticated:
    return False
  if user.is_support_staff:
    return True
  return article.author_id == user.id


def user_can_publish_article(user):
  return user.is_authenticated and user.is_knowledge_manager


def user_can_approve_article(user):
  return user.is_authenticated and user.is_knowledge_manager
