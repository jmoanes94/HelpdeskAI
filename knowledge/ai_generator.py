"""AI-powered article generation for support staff."""

import json
import logging

from django.conf import settings

logger = logging.getLogger(__name__)


def generate_article_from_prompt(prompt):
  """
  Generate a full knowledge base article from a staff prompt.
  Returns dict with title, excerpt, content (HTML), and faq.
  """
  from ai_assistant.services import _get_openai_client

  client = _get_openai_client()
  if not client:
    return _fallback_article(prompt)

  system_prompt = (
    'You are a technical documentation writer for an IT help desk. '
    'Generate a professional knowledge base article in JSON format with keys: '
    'title, excerpt (1-2 sentences), content (HTML with h2 sections for steps), '
    'faq (array of {question, answer} objects). '
    'Be clear, step-by-step, and professional.'
  )

  try:
    response = client.chat.completions.create(
      model=settings.OPENAI_CHAT_MODEL,
      messages=[
        {'role': 'system', 'content': system_prompt},
        {'role': 'user', 'content': f'Create an article about: {prompt}'},
      ],
      max_tokens=2000,
      temperature=0.4,
      response_format={'type': 'json_object'},
    )
    data = json.loads(response.choices[0].message.content)

    # Append FAQ section to content
    faq_html = ''
    if data.get('faq'):
      faq_html = '<h2>Frequently Asked Questions</h2>'
      for item in data['faq']:
        faq_html += f'<h3>{item["question"]}</h3><p>{item["answer"]}</p>'

    content = data.get('content', '') + faq_html

    return {
      'title': data.get('title', prompt.title()),
      'excerpt': data.get('excerpt', ''),
      'content': content,
      'faq': data.get('faq', []),
      'ai_generated': True,
    }
  except Exception as exc:
    logger.error('AI article generation failed: %s', exc)
    return _fallback_article(prompt)


def _fallback_article(prompt):
  """Template article when OpenAI is unavailable."""
  title = prompt.replace('create article about', '').strip().title()
  if not title:
    title = 'New Article'
  return {
    'title': title,
    'excerpt': f'A guide about {title.lower()}.',
    'content': (
      f'<h2>Overview</h2><p>This article covers {title.lower()}.</p>'
      f'<h2>Steps</h2><ol><li>Step one — describe the first action.</li>'
      f'<li>Step two — continue the process.</li>'
      f'<li>Step three — verify the result.</li></ol>'
      f'<h2>Frequently Asked Questions</h2>'
      f'<h3>Who can I contact for help?</h3>'
      f'<p>Contact IT support through the help desk ticket system.</p>'
    ),
    'faq': [],
    'ai_generated': False,
  }
