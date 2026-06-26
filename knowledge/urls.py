"""Knowledge base URL routes."""

from django.urls import path

from knowledge import views

app_name = 'knowledge'

urlpatterns = [
  path('', views.home, name='home'),
  path('search/global/', views.global_search_view, name='global_search'),
  path('knowledge/', views.ArticleListView.as_view(), name='article_list'),
  path('knowledge/search/', views.search_results, name='search'),
  path('knowledge/create/', views.ArticleCreateView.as_view(), name='article_create'),
  path('knowledge/ai-generate/', views.ai_generate_article, name='ai_generate'),
  path('knowledge/favorites/', views.favorites_view, name='favorites'),
  path('knowledge/recent/', views.recently_viewed_view, name='recently_viewed'),
  path('knowledge/review/', views.StaffArticleReviewView.as_view(), name='staff_review'),
  path('knowledge/category/<slug:slug>/', views.category_view, name='category'),
  path('knowledge/<slug:slug>/', views.ArticleDetailView.as_view(), name='article_detail'),
  path('knowledge/<slug:slug>/edit/', views.ArticleUpdateView.as_view(), name='article_edit'),
  path('knowledge/<slug:slug>/delete/', views.ArticleDeleteView.as_view(), name='article_delete'),
  path('knowledge/<slug:slug>/publish/', views.toggle_publish, name='article_publish'),
  path('knowledge/<slug:slug>/submit-review/', views.submit_for_review, name='submit_review'),
  path('knowledge/<slug:slug>/approve/', views.approve_article, name='approve_article'),
  path('knowledge/<slug:slug>/reject/', views.reject_article, name='reject_article'),
  path('knowledge/<slug:slug>/favorite/', views.toggle_favorite, name='article_favorite'),
  path('knowledge/<slug:slug>/feedback/', views.submit_feedback, name='article_feedback'),
  path('knowledge/<slug:slug>/comment/', views.add_article_comment, name='article_comment'),
  path('knowledge/<slug:slug>/attach/', views.upload_article_attachment, name='article_attach'),
  path('api/subcategories/', views.load_subcategories, name='load_subcategories'),
]
