"""Knowledge base models: categories, articles, tags, feedback."""

from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils.text import slugify


class Category(models.Model):
  """Top-level article category."""

  name = models.CharField(max_length=100, unique=True)
  slug = models.SlugField(max_length=120, unique=True, blank=True)
  description = models.TextField(blank=True)
  created_at = models.DateTimeField(auto_now_add=True)

  class Meta:
    verbose_name_plural = 'categories'
    ordering = ['name']

  def save(self, *args, **kwargs):
    if not self.slug:
      self.slug = slugify(self.name)
    super().save(*args, **kwargs)

  def __str__(self):
    return self.name

  def get_absolute_url(self):
    return reverse('knowledge:category', kwargs={'slug': self.slug})


class Subcategory(models.Model):
  """Nested category under a parent category."""

  name = models.CharField(max_length=100)
  slug = models.SlugField(max_length=120, blank=True)
  description = models.TextField(blank=True)
  category = models.ForeignKey(
    Category,
    on_delete=models.CASCADE,
    related_name='subcategories',
  )
  created_at = models.DateTimeField(auto_now_add=True)

  class Meta:
    verbose_name_plural = 'subcategories'
    ordering = ['name']
    unique_together = ['category', 'name']

  def save(self, *args, **kwargs):
    if not self.slug:
      self.slug = slugify(self.name)
    super().save(*args, **kwargs)

  def __str__(self):
    return f'{self.category.name} / {self.name}'


class Tag(models.Model):
  """Article tag for filtering and search."""

  name = models.CharField(max_length=50, unique=True)
  slug = models.SlugField(max_length=60, unique=True, blank=True)

  class Meta:
    ordering = ['name']

  def save(self, *args, **kwargs):
    if not self.slug:
      self.slug = slugify(self.name)
    super().save(*args, **kwargs)

  def __str__(self):
    return self.name


class Article(models.Model):
  """Knowledge base article with draft/publish workflow."""

  class Status(models.TextChoices):
    DRAFT = 'draft', 'Draft'
    PENDING_REVIEW = 'pending_review', 'Pending Review'
    PUBLISHED = 'published', 'Published'
    REJECTED = 'rejected', 'Rejected'
    ARCHIVED = 'archived', 'Archived'

  title = models.CharField(max_length=255)
  slug = models.SlugField(max_length=280, unique=True, blank=True)
  content = models.TextField()
  excerpt = models.TextField(blank=True, help_text='Short summary for listings')
  category = models.ForeignKey(
    Category,
    on_delete=models.SET_NULL,
    null=True,
    related_name='articles',
  )
  subcategory = models.ForeignKey(
    Subcategory,
    on_delete=models.SET_NULL,
    null=True,
    blank=True,
    related_name='articles',
  )
  tags = models.ManyToManyField(Tag, blank=True, related_name='articles')
  author = models.ForeignKey(
    settings.AUTH_USER_MODEL,
    on_delete=models.SET_NULL,
    null=True,
    related_name='articles',
  )
  status = models.CharField(
    max_length=20,
    choices=Status.choices,
    default=Status.DRAFT,
  )
  is_featured = models.BooleanField(default=False)
  views = models.PositiveIntegerField(default=0)
  created_at = models.DateTimeField(auto_now_add=True)
  updated_at = models.DateTimeField(auto_now=True)
  published_at = models.DateTimeField(null=True, blank=True)
  reviewed_by = models.ForeignKey(
    settings.AUTH_USER_MODEL,
    on_delete=models.SET_NULL,
    null=True,
    blank=True,
    related_name='articles_reviewed',
  )
  reviewed_at = models.DateTimeField(null=True, blank=True)
  rejection_reason = models.TextField(blank=True)
  ai_generated = models.BooleanField(default=False)

  class Meta:
    ordering = ['-created_at']

  def save(self, *args, **kwargs):
    if not self.slug:
      base = slugify(self.title)
      slug = base
      counter = 1
      while Article.objects.filter(slug=slug).exclude(pk=self.pk).exists():
        slug = f'{base}-{counter}'
        counter += 1
      self.slug = slug
    if not self.excerpt and self.content:
      self.excerpt = self.content[:200].replace('<', '').strip()
    super().save(*args, **kwargs)

  def __str__(self):
    return self.title

  def get_absolute_url(self):
    return reverse('knowledge:article_detail', kwargs={'slug': self.slug})

  @property
  def is_published(self):
    return self.status == self.Status.PUBLISHED

  @property
  def average_rating(self):
    feedback = self.feedback.filter(is_helpful=True)
    helpful = self.feedback.filter(is_helpful__isnull=False)
    if not helpful.exists():
      return 0
    return round(helpful.filter(is_helpful=True).count() / helpful.count() * 5, 1)

  @property
  def helpful_count(self):
    return self.feedback.filter(is_helpful=True).count()

  @property
  def not_helpful_count(self):
    return self.feedback.filter(is_helpful=False).count()


class ArticleVersion(models.Model):
  """Version history snapshot for article edits."""

  article = models.ForeignKey(
    Article,
    on_delete=models.CASCADE,
    related_name='versions',
  )
  title = models.CharField(max_length=255)
  content = models.TextField()
  edited_by = models.ForeignKey(
    settings.AUTH_USER_MODEL,
    on_delete=models.SET_NULL,
    null=True,
  )
  version_number = models.PositiveIntegerField()
  created_at = models.DateTimeField(auto_now_add=True)
  change_note = models.CharField(max_length=255, blank=True)

  class Meta:
    ordering = ['-version_number']
    unique_together = ['article', 'version_number']

  def __str__(self):
    return f'{self.article.title} v{self.version_number}'


class Feedback(models.Model):
  """Thumbs up/down feedback with optional reason."""

  article = models.ForeignKey(
    Article,
    on_delete=models.CASCADE,
    related_name='feedback',
  )
  user = models.ForeignKey(
    settings.AUTH_USER_MODEL,
    on_delete=models.CASCADE,
    related_name='feedback',
  )
  is_helpful = models.BooleanField(null=True)
  not_helpful_reason = models.TextField(blank=True)
  rating = models.PositiveSmallIntegerField(
    choices=[(i, str(i)) for i in range(1, 6)],
    null=True,
    blank=True,
  )
  comment = models.TextField(blank=True)
  created_at = models.DateTimeField(auto_now_add=True)

  class Meta:
    unique_together = ['article', 'user']
    ordering = ['-created_at']

  def __str__(self):
    return f'{self.user.username} rated {self.article.title}: {self.rating}'


class FavoriteArticle(models.Model):
  """User-saved favorite articles."""

  user = models.ForeignKey(
    settings.AUTH_USER_MODEL,
    on_delete=models.CASCADE,
    related_name='favorites',
  )
  article = models.ForeignKey(
    Article,
    on_delete=models.CASCADE,
    related_name='favorited_by',
  )
  created_at = models.DateTimeField(auto_now_add=True)

  class Meta:
    unique_together = ['user', 'article']
    ordering = ['-created_at']


class RecentlyViewed(models.Model):
  """Track recently viewed articles per user."""

  user = models.ForeignKey(
    settings.AUTH_USER_MODEL,
    on_delete=models.CASCADE,
    related_name='recently_viewed',
  )
  article = models.ForeignKey(
    Article,
    on_delete=models.CASCADE,
    related_name='recent_views',
  )
  viewed_at = models.DateTimeField(auto_now=True)

  class Meta:
    ordering = ['-viewed_at']
    unique_together = ['user', 'article']


class ArticleAttachment(models.Model):
  """File attachments for knowledge base articles."""

  article = models.ForeignKey(
    Article,
    on_delete=models.CASCADE,
    related_name='attachments',
  )
  file = models.FileField(upload_to='article_attachments/')
  filename = models.CharField(max_length=255)
  uploaded_by = models.ForeignKey(
    settings.AUTH_USER_MODEL,
    on_delete=models.SET_NULL,
    null=True,
  )
  uploaded_at = models.DateTimeField(auto_now_add=True)

  def __str__(self):
    return self.filename


class ArticleComment(models.Model):
  """Comments on articles for discussion and global search."""

  article = models.ForeignKey(
    Article,
    on_delete=models.CASCADE,
    related_name='comments',
  )
  user = models.ForeignKey(
    settings.AUTH_USER_MODEL,
    on_delete=models.CASCADE,
    related_name='article_comments',
  )
  content = models.TextField()
  created_at = models.DateTimeField(auto_now_add=True)

  class Meta:
    ordering = ['created_at']

  def __str__(self):
    return f'{self.user.username} on {self.article.title}'
