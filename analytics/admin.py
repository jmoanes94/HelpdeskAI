from django.contrib import admin

from analytics.models import ArticleView, FailedSearch, KeywordStat


admin.site.register(ArticleView)
admin.site.register(FailedSearch)


@admin.register(KeywordStat)
class KeywordStatAdmin(admin.ModelAdmin):
  list_display = ['keyword', 'search_count', 'last_searched']
