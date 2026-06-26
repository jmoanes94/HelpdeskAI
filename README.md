# AI HelpDesk Pro

A portfolio-grade, AI-powered Help Desk Knowledge Base built with **Django**, **OpenAI RAG**, **Django Channels**, **Chart.js**, and **Docker**.

## Feature Highlights

| Feature | Description |
|---------|-------------|
| **AI Chat Assistant** | ChatGPT-style UI, conversation history, follow-up questions, copy response, typing animation, source citations |
| **Article Approval Workflow** | Draft → Pending Review → Approved by Knowledge Manager → Published |
| **Kanban Ticket Board** | Drag-and-drop columns: Open, Assigned, In Progress, Testing, Closed |
| **Real-Time Notifications** | Django Channels WebSockets + in-app toasts |
| **Knowledge Gap Detection** | Dashboard of failed searches showing what articles to create |
| **Article Feedback** | Thumbs up/down with "why not helpful" reason |
| **AI Article Generator** | Staff generates title, steps, FAQ from a prompt |
| **Dashboard Charts** | Search trends, AI usage, tickets/month, popular articles, resolution time |
| **File Attachments** | PDF, DOCX, images on articles and tickets |
| **Audit Logs** | Login, edits, approvals, role changes, ticket updates |
| **Global Search** | Search articles, tickets, users, and comments |
| **Dark Mode** | DB-backed user preference + localStorage sync |
| **User Avatars** | Profile image upload with initials fallback |
| **REST API** | Full DRF endpoints including `/api/chat/` |
| **Docker Deployment** | Dockerfile, docker-compose, Nginx, Gunicorn/Daphne |

## Tech Stack

Python · Django 5 · Django REST Framework · PostgreSQL · Redis · Django Channels · OpenAI API · RAG · Chart.js · Docker · Nginx

## Quick Start

```bash
cd HelpDeskAI
pip install -r requirements.txt
copy .env.example .env
python manage.py migrate
python manage.py seed_data
python manage.py runserver
```

For WebSocket support in development, use Daphne:

```bash
daphne -b 127.0.0.1 -p 8000 config.asgi:application
```

## Demo Accounts

| Username | Password | Role |
|----------|----------|------|
| `admin` | `admin123` | Admin |
| `manager` | `manager123` | Knowledge Manager |
| `staff` | `staff123` | Support Staff |
| `employee` | `employee123` | Employee |

## Roles & Workflow

1. **Support Staff** creates articles (Draft) or uses AI Article Generator
2. Staff submits article for **Pending Review**
3. **Knowledge Manager** approves → Published, or rejects with reason
4. **Employees** search, use AI chat, rate articles, create tickets
5. **Admin** views analytics, knowledge gaps, audit logs, manages users

## Key URLs

| URL | Page |
|-----|------|
| `/` | Home |
| `/ai/` | AI Chat Assistant |
| `/search/global/` | Global Search |
| `/tickets/kanban/` | Kanban Board |
| `/knowledge/ai-generate/` | AI Article Generator |
| `/dashboard/admin/` | Admin Analytics |
| `/dashboard/knowledge-gaps/` | Knowledge Gap Detection |
| `/audit/` | Audit Logs |

## REST API

```
POST /api/chat/          {"message": "How do I reset VPN password?"}
POST /api/search/        {"query": "VPN password reset"}
GET  /api/articles/
GET  /api/tickets/
GET  /api/analytics/     (admin)
```

## Docker Production

```bash
docker-compose up --build
```

Services: `web` (Daphne), `db` (PostgreSQL), `redis` (Channels), `nginx`

Set in `.env`:
```env
DJANGO_DEBUG=False
DJANGO_SECRET_KEY=your-production-key
OPENAI_API_KEY=sk-...
REDIS_URL=redis://redis:6379/0
DB_HOST=db
```

## Deploy on Render (Simple)

### Option A — One-click Blueprint

1. Push this repo to GitHub.
2. In [Render Dashboard](https://dashboard.render.com/) → **New** → **Blueprint**.
3. Connect the repo — Render reads `render.yaml` and creates:
   - Web service (`helpdesk-ai`)
   - PostgreSQL database (`helpdesk-db`)
4. Add your **`OPENAI_API_KEY`** in the web service Environment tab.
5. Deploy. First deploy runs migrations + demo seed data automatically.

### Option B — Manual Web Service

| Setting | Value |
|---------|-------|
| **Runtime** | Python 3 |
| **Build Command** | `./build.sh` |
| **Start Command** | `daphne -b 0.0.0.0 -p $PORT config.asgi:application` |
| **Health Check** | `/` |

Create a **PostgreSQL** database on Render, then link `DATABASE_URL` to the web service.

### Required environment variables (Render)

| Variable | Value |
|----------|-------|
| `DJANGO_DEBUG` | `False` |
| `DJANGO_SECRET_KEY` | Generate a random secret |
| `DATABASE_URL` | From Render PostgreSQL (auto-linked) |
| `OPENAI_API_KEY` | Your OpenAI key |
| `RUN_SEED_DATA` | `true` on first deploy only |
| `CSRF_TRUSTED_ORIGINS` | `https://your-app.onrender.com` |

`RENDER_EXTERNAL_HOSTNAME` and `RENDER=true` are set automatically by Render.

### After first deploy

1. Open `https://your-app.onrender.com`
2. Login with demo account: `admin` / `admin123`
3. Set `RUN_SEED_DATA=false` for future deploys (optional)
4. Run AI indexing once if needed: **Shell** → `python manage.py index_articles`

### Notes

- **Redis is optional** on Render free tier — single-instance WebSockets use in-memory channels.
- **Uploaded files** are stored on ephemeral disk; for production file persistence use S3/Cloudinary later.
- **Free tier** spins down after inactivity; first request may take ~30s to wake up.

## OpenAI Setup

```bash
python manage.py index_articles
```

Indexes published articles for RAG vector search.

## Project Structure

```
accounts/       User roles, avatars, theme preference
knowledge/      Articles, approval workflow, AI generator, global search
ai_assistant/   RAG chat, embeddings, search history
tickets/        Kanban board, comments, attachments
analytics/      Dashboards, knowledge gaps, Chart.js
notifications/  WebSocket real-time alerts
auditlog/       Enterprise audit trail
```

## License

MIT — portfolio and educational use.
