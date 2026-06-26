"""RAG pipeline: embeddings, vector search, and OpenAI answer generation."""

import logging
import math
import re

from django.conf import settings
from django.utils.html import strip_tags

from ai_assistant.models import AIQueryLog, ArticleEmbedding
from knowledge.models import Article

logger = logging.getLogger(__name__)


def _get_openai_client():
  """Return OpenAI client or None if API key is missing."""
  if not settings.OPENAI_API_KEY:
    return None
  try:
    from openai import OpenAI
    return OpenAI(api_key=settings.OPENAI_API_KEY)
  except Exception as exc:
    logger.error('Failed to initialize OpenAI client: %s', exc)
    return None


def cosine_similarity(vec_a, vec_b):
  """Compute cosine similarity between two vectors."""
  if not vec_a or not vec_b or len(vec_a) != len(vec_b):
    return 0.0
  dot = sum(a * b for a, b in zip(vec_a, vec_b))
  norm_a = math.sqrt(sum(a * a for a in vec_a))
  norm_b = math.sqrt(sum(b * b for b in vec_b))
  if norm_a == 0 or norm_b == 0:
    return 0.0
  return dot / (norm_a * norm_b)


def generate_embedding(text):
  """Generate embedding vector for text using OpenAI."""
  client = _get_openai_client()
  if not client:
    return None
  clean_text = strip_tags(text)[:8000]
  try:
    response = client.embeddings.create(
      model=settings.OPENAI_EMBEDDING_MODEL,
      input=clean_text,
    )
    return response.data[0].embedding
  except Exception as exc:
    logger.error('Embedding generation failed: %s', exc)
    return None


def index_article(article):
  """Create or update vector embedding for an article."""
  text = f'{article.title}\n{strip_tags(article.content)}'
  embedding = generate_embedding(text)
  if embedding is None:
    return False
  ArticleEmbedding.objects.update_or_create(
    article=article,
    defaults={
      'embedding': embedding,
      'model_name': settings.OPENAI_EMBEDDING_MODEL,
    },
  )
  return True


def index_all_published_articles():
  """Re-index all published articles."""
  articles = Article.objects.filter(status=Article.Status.PUBLISHED)
  count = 0
  for article in articles:
    if index_article(article):
      count += 1
  return count


def retrieve_relevant_articles(query, top_k=None):
  """
  Retrieve articles by semantic similarity.
  Falls back to keyword search when OpenAI is unavailable.
  """
  top_k = top_k or settings.RAG_TOP_K
  query_embedding = generate_embedding(query)

  if query_embedding:
    scored = []
    embeddings = ArticleEmbedding.objects.select_related('article').filter(
      article__status=Article.Status.PUBLISHED,
    )
    for emb in embeddings:
      score = cosine_similarity(query_embedding, emb.embedding)
      if score >= settings.RAG_SIMILARITY_THRESHOLD:
        scored.append((emb.article, score))
    scored.sort(key=lambda x: x[1], reverse=True)
    if scored:
      return scored[:top_k]

  # Keyword fallback when embeddings unavailable or no matches
  return _keyword_search(query, top_k)


def _keyword_search(query, top_k):
  """Simple keyword-based article retrieval fallback."""
  words = [w for w in re.split(r'\W+', query.lower()) if len(w) > 2]
  if not words:
    return []

  articles = Article.objects.filter(status=Article.Status.PUBLISHED)
  scored = []
  for article in articles:
    text = f'{article.title} {strip_tags(article.content)}'.lower()
    score = sum(1 for w in words if w in text) / len(words)
    if score > 0:
      scored.append((article, score))
  scored.sort(key=lambda x: x[1], reverse=True)
  return scored[:top_k]


def generate_ai_answer(query, user=None, conversation_history=None):
  """
  RAG answer generation: retrieve articles, then ask GPT.
  Returns dict with answer, sources, confidence, and suggested articles.
  """
  retrieved = retrieve_relevant_articles(query)
  sources = []
  context_parts = []

  for article, score in retrieved:
    excerpt = strip_tags(article.content)[:500]
    context_parts.append(f'Article: {article.title}\n{excerpt}')
    sources.append({
      'id': article.id,
      'title': article.title,
      'slug': article.slug,
      'score': round(score, 3),
      'url': article.get_absolute_url(),
    })

  client = _get_openai_client()

  if client and context_parts:
    system_prompt = (
      'You are a helpful IT help desk assistant. Answer questions based ONLY '
      'on the provided knowledge base articles. If the answer is not in the '
      'context, say you could not find a definitive answer and suggest '
      'creating a support ticket. Be concise and professional.'
    )
    context = '\n\n---\n\n'.join(context_parts)
    messages = [{'role': 'system', 'content': system_prompt}]
    if conversation_history:
      messages.extend(conversation_history[-6:])
    messages.append({
      'role': 'user',
      'content': f'Context:\n{context}\n\nQuestion: {query}',
    })

    try:
      response = client.chat.completions.create(
        model=settings.OPENAI_CHAT_MODEL,
        messages=messages,
        max_tokens=800,
        temperature=0.3,
      )
      answer = response.choices[0].message.content
      tokens = response.usage.total_tokens if response.usage else 0
      confidence = min(0.95, 0.5 + (retrieved[0][1] if retrieved else 0) * 0.5)
      follow_ups = _generate_follow_up_questions(query, answer, client)

      AIQueryLog.objects.create(
        user=user,
        query=query,
        response_summary=answer[:500],
        model_used=settings.OPENAI_CHAT_MODEL,
        tokens_used=tokens,
        sources_count=len(sources),
        confidence=confidence,
      )

      return {
        'answer': answer,
        'sources': sources,
        'confidence': round(confidence, 2),
        'suggested_articles': sources,
        'follow_up_questions': follow_ups,
        'found': True,
      }
    except Exception as exc:
      logger.error('OpenAI chat completion failed: %s', exc)

  # Fallback without OpenAI
  if retrieved:
    article, score = retrieved[0]
    excerpt = strip_tags(article.content)[:400]
    return {
      'answer': (
        f'Based on our knowledge base, the most relevant article is '
        f'"{article.title}": {excerpt}...'
      ),
      'sources': sources,
      'confidence': round(score, 2),
      'suggested_articles': sources,
      'follow_up_questions': _default_follow_ups(query),
      'found': True,
    }

  return {
    'answer': (
      'I could not find a relevant answer in our knowledge base. '
      'Would you like to create a support ticket?'
    ),
    'sources': [],
    'confidence': 0.0,
    'suggested_articles': [],
    'follow_up_questions': [
      'How do I create a support ticket?',
      'Can I speak to a support agent?',
    ],
    'found': False,
  }


def _generate_follow_up_questions(query, answer, client):
  """Generate 3 suggested follow-up questions."""
  try:
    response = client.chat.completions.create(
      model=settings.OPENAI_CHAT_MODEL,
      messages=[
        {
          'role': 'system',
          'content': 'Generate exactly 3 short follow-up questions a user might ask next. Return as JSON array of strings.',
        },
        {'role': 'user', 'content': f'Original question: {query}\nAnswer given: {answer[:300]}'},
      ],
      max_tokens=150,
      temperature=0.5,
      response_format={'type': 'json_object'},
    )
    import json
    data = json.loads(response.choices[0].message.content)
    questions = data.get('questions', data.get('follow_up_questions', []))
    if isinstance(questions, list) and questions:
      return questions[:3]
  except Exception:
    pass
  return _default_follow_ups(query)


def _default_follow_ups(query):
  """Generic follow-up suggestions."""
  return [
    f'Can you explain more about {query[:30]}?',
    'Are there related articles I should read?',
    'What if this solution does not work?',
  ]


def get_related_articles(article, limit=4):
  """Suggest related articles via embedding similarity."""
  try:
    emb = article.embedding
  except ArticleEmbedding.DoesNotExist:
    index_article(article)
    try:
      emb = article.embedding
    except ArticleEmbedding.DoesNotExist:
      return Article.objects.filter(
        category=article.category,
        status=Article.Status.PUBLISHED,
      ).exclude(pk=article.pk)[:limit]

  scored = []
  for other_emb in ArticleEmbedding.objects.select_related('article').filter(
    article__status=Article.Status.PUBLISHED,
  ).exclude(article_id=article.pk):
    score = cosine_similarity(emb.embedding, other_emb.embedding)
    scored.append((other_emb.article, score))

  scored.sort(key=lambda x: x[1], reverse=True)
  return [a for a, _ in scored[:limit]]
