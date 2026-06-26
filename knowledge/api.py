"""Knowledge base REST API."""

from rest_framework import serializers, viewsets
from rest_framework.permissions import IsAuthenticatedOrReadOnly

from knowledge.models import Article, Category, Feedback, Tag


class TagSerializer(serializers.ModelSerializer):
  class Meta:
    model = Tag
    fields = ['id', 'name', 'slug']


class CategorySerializer(serializers.ModelSerializer):
  class Meta:
    model = Category
    fields = ['id', 'name', 'slug', 'description']


class ArticleSerializer(serializers.ModelSerializer):
  tags = TagSerializer(many=True, read_only=True)
  author_name = serializers.CharField(source='author.username', read_only=True)
  category_name = serializers.CharField(source='category.name', read_only=True)

  class Meta:
    model = Article
    fields = [
      'id', 'title', 'slug', 'content', 'excerpt', 'category', 'category_name',
      'subcategory', 'tags', 'author', 'author_name', 'status', 'is_featured',
      'views', 'created_at', 'updated_at', 'published_at',
    ]
    read_only_fields = ['author', 'views', 'created_at', 'updated_at']


class ArticleViewSet(viewsets.ModelViewSet):
  queryset = Article.objects.select_related('category', 'author').prefetch_related('tags')
  serializer_class = ArticleSerializer
  permission_classes = [IsAuthenticatedOrReadOnly]
  lookup_field = 'slug'

  def get_queryset(self):
    qs = super().get_queryset()
    if not (self.request.user.is_authenticated and self.request.user.is_support_staff):
      qs = qs.filter(status=Article.Status.PUBLISHED)
    return qs

  def perform_create(self, serializer):
    serializer.save(author=self.request.user)


class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
  queryset = Category.objects.all()
  serializer_class = CategorySerializer
  lookup_field = 'slug'


class TagViewSet(viewsets.ReadOnlyModelViewSet):
  queryset = Tag.objects.all()
  serializer_class = TagSerializer
  lookup_field = 'slug'


class FeedbackSerializer(serializers.ModelSerializer):
  class Meta:
    model = Feedback
    fields = ['id', 'article', 'user', 'rating', 'comment', 'created_at']
    read_only_fields = ['user', 'created_at']

  def create(self, validated_data):
    validated_data['user'] = self.context['request'].user
    return super().create(validated_data)


class FeedbackViewSet(viewsets.ModelViewSet):
  queryset = Feedback.objects.select_related('article', 'user')
  serializer_class = FeedbackSerializer
  permission_classes = [IsAuthenticatedOrReadOnly]

  def get_queryset(self):
    qs = super().get_queryset()
    if self.request.user.is_authenticated:
      return qs.filter(user=self.request.user)
    return qs.none()
