from django.contrib import admin

from knowledge.models import (
  Article,
  ArticleAttachment,
  ArticleComment,
  ArticleVersion,
  Category,
  FavoriteArticle,
  Feedback,
  RecentlyViewed,
  Subcategory,
  Tag,
)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
  prepopulated_fields = {'slug': ('name',)}
  search_fields = ['name']


@admin.register(Subcategory)
class SubcategoryAdmin(admin.ModelAdmin):
  list_filter = ['category']
  prepopulated_fields = {'slug': ('name',)}


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
  prepopulated_fields = {'slug': ('name',)}


class ArticleVersionInline(admin.TabularInline):
  model = ArticleVersion
  extra = 0
  readonly_fields = ['version_number', 'edited_by', 'created_at']


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
  list_display = ['title', 'status', 'category', 'author', 'is_featured', 'ai_generated', 'views']
  list_filter = ['status', 'category', 'is_featured', 'ai_generated']
  search_fields = ['title', 'content']
  prepopulated_fields = {'slug': ('title',)}
  inlines = [ArticleVersionInline]


@admin.register(Feedback)
class FeedbackAdmin(admin.ModelAdmin):
  list_display = ['article', 'user', 'is_helpful', 'rating', 'created_at']
  list_filter = ['is_helpful']


admin.site.register(FavoriteArticle)
admin.site.register(RecentlyViewed)
admin.site.register(ArticleAttachment)
admin.site.register(ArticleComment)
