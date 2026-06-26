"""Re-index all published articles for RAG vector search."""

from django.core.management.base import BaseCommand

from ai_assistant.services import index_all_published_articles


class Command(BaseCommand):
  help = 'Generate OpenAI embeddings for all published articles'

  def handle(self, *args, **options):
    count = index_all_published_articles()
    self.stdout.write(self.style.SUCCESS(f'Indexed {count} articles.'))
