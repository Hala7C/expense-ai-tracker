
# AI Expense Tracker

A full-stack expense tracking application for freelancers, with AI-assisted
receipt categorization, anomaly detection, and OCR-based receipt parsing —
built end-to-end and deployed to AWS.

**Live demo:** [add your CloudFront/EB URLs here once stable]
**Repo:** [add your GitHub link]

---

## What it does

- Track expenses with categories, receipts, and monthly reporting
- Upload a photo of a receipt → OCR extracts the text → an LLM suggests a
  category and flags anomalies, using the real receipt content as context
- Visual dashboard with category breakdowns and 6-month spending trends
- JWT-authenticated multi-user support, with strict per-user data isolation

---

## Architecture

```
[React SPA]  --HTTPS-->  [CloudFront]  --OAC-->  [S3, private bucket]

[React SPA]  --HTTP-->  [Django REST API on Elastic Beanstalk]
                                |
                    +-----------+-----------+
                    |           |           |
              [RDS Postgres] [S3 - receipts] [OCR.space / OpenRouter]
```

- **Backend:** Django + Django REST Framework, JWT auth, PostgreSQL
- **Frontend:** React (Vite), React Router, Recharts
- **AI:** pluggable provider layer (Anthropic / OpenRouter / Gemini) —
  swappable via one environment variable, no code changes
- **OCR:** OCR.space, feeding extracted receipt text into the AI
  categorization prompt for better accuracy than merchant name alone
- **Infrastructure:** AWS RDS, Elastic Beanstalk, S3, CloudFront (with
  Origin Access Control - the bucket is fully private, only CloudFront
  can read from it)
- **CI:** GitHub Actions - runs the Django test suite and a frontend
  build check on every push

---

## Engineering decisions worth highlighting

**Provider isolation for AI and OCR.** Both the AI categorizer and the
OCR service are built as small, isolated functions with a single
provider-calling function at the center. This meant switching from
Anthropic to OpenRouter, and from AWS Textract to OCR.space, was a
one-file change each time - not a rewrite. It also means both are cleanly
mockable in tests, with zero real API calls made during the test suite.

**Graceful degradation over hard failures.** If the AI categorization
call fails, the expense still saves - it just stays uncategorized. If OCR
fails, the receipt still uploads - it just has no extracted text. Neither
third-party dependency can block the user from doing the core task.

**Cache-aside pattern for monthly reports.** Rather than aggregating
`SUM()`/`GROUP BY` queries on every dashboard load, closed months are
computed once and cached in a dedicated `MonthlyReport` table; the
current (still-changing) month is always recomputed live. This is the
same reasoning that scales up to a proper caching layer (Redis) later,
without needing one for a project at this scale today.

**Object-level access control via queryset scoping.** Every endpoint
filters querysets by `request.user` before lookup, so a user requesting
another user's resource by ID gets a 404, not a 403 - avoiding leaking
even the existence of data that isn't theirs.

**Private S3 + CloudFront Origin Access Control**, rather than a public
bucket with static website hosting. Nothing in S3 is publicly reachable
except through CloudFront specifically.

---

## What I'd do differently at production scale

- **HTTPS on the backend.** Currently deployed over HTTP only (single-instance
  EB environment, no load balancer/ACM certificate/custom domain). Production
  would need an Application Load Balancer with an ACM certificate and a real
  domain - I scoped this out deliberately for cost reasons on a personal
  project, but it's the clear next step.
- **Async AI/OCR calls.** Both currently run synchronously inside the
  request/response cycle. At real scale, these would move to a task queue
  (Celery + Redis/SQS) so a slow third-party API call doesn't hold up the
  HTTP response.
- **Scoped IAM policies.** Deployment currently uses broad `*FullAccess`
  policies for simplicity. Production would use least-privilege custom
  policies per service.
- **Staging environment.** Deploys currently go straight from local dev to
  the single production-like environment. A real team setup would add a
  staging environment migrations are tested against first.

---

## Local development

    # backend
    docker run --name expense-db -e POSTGRES_DB=expense_tracker
    -e POSTGRES_USER=postgres -e POSTGRES_PASSWORD=postgres
    -p 5432:5432 -d postgres:16
    python -m venv venv && source venv/bin/activate
    pip install -r requirements.txt
    cp .env.example .env   # fill in real values
    python manage.py migrate
    python manage.py runserver

    # frontend
    cd frontend
    npm install
    npm run dev

## Running tests

    python manage.py test tests

---



88% test coverage on the
core expense/receipt/AI pipeline

## Deployment

See `docs/DEPLOYMENT.md` for the full AWS setup (RDS, Elastic Beanstalk,
S3, CloudFront).
