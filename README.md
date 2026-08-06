# AI Expense Tracker (backend scaffold)

A SaaS-style expense tracking API for freelancers/small businesses, with
AI-assisted expense categorization and anomaly flagging.

This is a **starting scaffold** — models, serializers, views, and the AI
service layer are in place; you build out from here following the
`SRS.md` and `PROJECT_PLAN.md` in the parent deliverable.

## Stack

- Django 5 + Django REST Framework
- PostgreSQL
- JWT auth (`djangorestframework-simplejwt`)
- Anthropic API for categorization (`expenses/services/ai_categorizer.py`)

## Getting started

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env            # then fill in real values
# create a local Postgres DB matching .env, or point DB_HOST at a hosted one

python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

## Project layout

```
config/             Django project settings, root URLs, WSGI
expenses/           Main app: models, serializers, views, urls, admin
expenses/services/  AI categorization service (isolated, mockable)
tests/              Unit tests (pytest)
```

## Key API endpoints

| Method   | Endpoint                       | Purpose                   |
| -------- | ------------------------------ | ------------------------- |
| POST     | /api/auth/token/               | Obtain JWT (login)        |
| POST     | /api/auth/token/refresh/       | Refresh JWT               |
| GET/POST | /api/expenses/                 | List / create expenses    |
| POST     | /api/expenses/{id}/categorize/ | Trigger AI categorization |
| GET/POST | /api/receipts/                 | Upload / list receipts    |
| GET      | /api/reports/current/          | Current month summary     |
| GET/POST | /api/categories/               | List / create categories  |

## Next steps (see PROJECT_PLAN.md)

1. Wire up receipt text extraction (OCR) before calling the categorizer.
2. Build the React frontend against this API.
3. Add caching for monthly reports (currently computed on the fly).
4. Deploy to AWS (RDS for Postgres, EC2/ECS or Elastic Beanstalk for the app).
5. Currently deployed over HTTP only (single-instance EB environment without a load balancer). Production hardening would add a load balancer with an ACM TLS certificate to enable proper HTTPS.
