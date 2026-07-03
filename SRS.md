# Software Requirements Specification
## AI Expense Tracker — Portfolio Project

**Version:** 1.0
**Date:** July 2026
**Prepared for:** Portfolio / CV project targeting the UK software engineering market

---

## 1. Introduction

### 1.1 Purpose
This document specifies the functional and non-functional requirements for
an AI-assisted expense tracking web application for freelancers and small
business owners. It is intended to guide development and to serve as a
reference artifact demonstrating requirements-engineering skill for a CV
portfolio.

### 1.2 Scope
The system allows a user to record expenses, upload receipts, receive an
AI-suggested category and anomaly flag for each expense, and view a
monthly spending summary. It is a single-tenant-per-user SaaS-style web
application: backend REST API + frontend single-page app, deployed to the
cloud.

**In scope:** expense CRUD, receipt upload, AI categorization, monthly
reporting, JWT authentication, cloud deployment.

**Out of scope (v1):** multi-currency conversion, team/multi-user
accounts, invoicing/billing clients, bank account integration.

### 1.3 Definitions
- **Expense** — a single recorded outgoing payment.
- **Category** — a classification label for an expense (e.g. Software, Travel).
- **Anomaly** — an expense flagged by the AI as unusual relative to its category/history.
- **Receipt** — an uploaded image/PDF evidencing an expense.

### 1.4 Intended audience
Developer (self), and reviewers of the CV/portfolio (recruiters, hiring
managers, technical interviewers).

---

## 2. Overall Description

### 2.1 Product perspective
A new, standalone system. Not integrated with any existing product. Built
to demonstrate full-stack, cloud, and applied-AI competency in a single
project.

### 2.2 User classes
| User class | Description |
|---|---|
| Registered user | Freelancer/small business owner who logs expenses and views reports |
| Admin | Developer, via Django admin, for support and data inspection |

### 2.3 Operating environment
- Backend: Python/Django REST API, containerized or deployed via AWS Elastic Beanstalk/ECS
- Database: PostgreSQL (AWS RDS)
- Frontend: React SPA, served separately (e.g. S3/CloudFront or Vercel)
- AI provider: Anthropic API (Claude) over HTTPS

### 2.4 Design and implementation constraints
- Must be deployable on AWS free-tier-compatible services where possible (cost constraint for a personal project)
- AI API calls must not block core CRUD operations if the AI call fails (graceful degradation)
- Must follow REST conventions or the app loses credibility as a serious demonstration piece

### 2.5 Assumptions and dependencies
- User has a valid Anthropic (or equivalent) API key
- Receipt OCR/text extraction may initially be manual text entry, with OCR added as a stretch goal
- Single currency (GBP) assumed for v1 reporting

---

## 3. Functional Requirements

### FR-1 Authentication
- FR-1.1 A user shall be able to register with email + password
- FR-1.2 A user shall be able to log in and receive a JWT access + refresh token
- FR-1.3 All expense/report endpoints shall require a valid JWT

### FR-2 Expense management
- FR-2.1 A user shall be able to create, view, update, and delete their own expenses
- FR-2.2 An expense shall record: amount, currency, merchant, description, date, category
- FR-2.3 A user shall not be able to view or modify another user's expenses
- FR-2.4 A user shall be able to filter their expense list by category and date range

### FR-3 Receipt upload
- FR-3.1 A user shall be able to attach a receipt file (image or PDF) to an expense
- FR-3.2 The system shall store the receipt and (optionally) extracted text for AI input

### FR-4 AI categorization
- FR-4.1 On creation (or on manual request), the system shall send expense details to the AI service and receive a suggested category
- FR-4.2 The AI response shall include a confidence score (0–1)
- FR-4.3 The AI shall flag an expense as a potential anomaly with a reason, where applicable
- FR-4.4 If the AI call fails, the expense shall still save successfully with category left for manual entry (no hard dependency)
- FR-4.5 A user shall be able to accept or override the AI-suggested category

### FR-5 Reporting
- FR-5.1 The system shall compute a current-month summary: total spend and breakdown by category
- FR-5.2 The system shall support retrieving summaries for past months
- FR-5.3 Reports shall be scoped strictly to the requesting user's data

### FR-6 Admin
- FR-6.1 An admin shall be able to view/manage all data via Django admin for support purposes

---

## 4. Non-Functional Requirements

| ID | Requirement |
|---|---|
| NFR-1 | API responses for standard CRUD operations shall return within 500ms under normal load |
| NFR-2 | AI categorization calls (external, slower) shall be handled asynchronously or with a visible "processing" state in the UI so the user isn't blocked |
| NFR-3 | Passwords shall be hashed (Django default); no plaintext storage |
| NFR-4 | All API traffic shall be served over HTTPS in production |
| NFR-5 | AI API keys and DB credentials shall be stored in environment variables, never committed to source control |
| NFR-6 | The system shall be horizontally scalable at the app-server layer (stateless API, session state in JWT not server memory) |
| NFR-7 | Codebase shall include automated tests covering the AI service layer and core CRUD endpoints |
| NFR-8 | The system shall log AI failures without exposing internal errors to the end user |

---

## 5. System Architecture (overview)

```
[React SPA] --HTTPS--> [Django REST API on AWS EC2/ECS]
                              |
                     +--------+--------+
                     |                 |
              [PostgreSQL RDS]   [Anthropic API]
                     |
              [S3 - receipt files]
```

- **Presentation layer:** React SPA, calls REST API with JWT bearer tokens
- **Application layer:** Django + DRF, business logic in viewsets and an isolated `services/` module for AI calls
- **Data layer:** PostgreSQL for structured data, S3 (or local media in dev) for receipt files
- **External integration:** Anthropic API, called only from `ai_categorizer.py` to keep the integration swappable and testable

---

## 6. Data Model Summary

- **Category** (name, is_default)
- **Expense** (user, category, amount, currency, merchant, description, date_incurred, status, ai_suggested_category, ai_confidence, is_anomaly, anomaly_reason)
- **Receipt** (expense, file, raw_extracted_text)
- **MonthlyReport** (user, year, month, total_spent, breakdown_by_category)

Full field definitions are in `expenses/models.py`.

---

## 7. Project Plan — Weekly Task Breakdown

Assumes part-time work (~10–15 hrs/week) alongside job searching, over 8 weeks.

### Week 1 — Foundations & data model
- Set up repo, virtual env, project structure (this scaffold)
- Configure PostgreSQL locally, run initial migrations
- Implement `Category` and `Expense` models + admin registration
- Write model-level tests (basic validation)

### Week 2 — Core API
- Build `ExpenseViewSet`, `CategoryViewSet` with DRF
- Implement JWT auth (register/login/refresh)
- Postman/Insomnia collection for manual API testing
- Enforce per-user data isolation (`get_queryset` filtering)

### Week 3 — Frontend skeleton
- Scaffold React app (Vite or CRA), routing, auth screens (login/register)
- Expense list view + create/edit form wired to the API
- Basic styling (keep simple — functionality over polish at this stage)

### Week 4 — AI integration
- Implement `ai_categorizer.py` service (isolated, mockable — as scaffolded)
- Wire "categorize" action into expense creation flow
- Handle failure gracefully (fallback to "Uncategorized")
- Unit tests mocking the AI provider call

### Week 5 — Receipts & anomaly detection
- Add receipt upload (file field, S3 or local storage in dev)
- Optional: basic OCR/text extraction before AI categorization
- Surface anomaly flag + reason in the API response and frontend

### Week 6 — Reporting & dashboard
- Implement current-month and historical summary endpoints
- Build a simple dashboard view (charts) in the frontend
- Add caching consideration for `MonthlyReport` (stretch: scheduled recompute)

### Week 7 — Deployment
- Provision AWS RDS (Postgres) and an EC2/ECS instance or Elastic Beanstalk environment
- Configure environment variables, HTTPS, allowed hosts
- Deploy backend; deploy frontend (S3/CloudFront or Vercel)
- Smoke-test the full flow in production

### Week 8 — Testing, polish, documentation
- Fill test coverage gaps (aim for core flows covered, not 100%)
- Set up a basic GitHub Actions CI pipeline (lint + test on push)
- Write the case-study README: problem, architecture decisions, tradeoffs, what you'd improve at scale
- Record a short demo (screen recording or GIF) for the portfolio page

---

## 8. Acceptance Criteria (v1 "done")
- A user can register, log in, add an expense, upload a receipt, and see an AI-suggested category
- A user can view a monthly spending summary broken down by category
- The app is live at a public URL, backed by AWS RDS
- The repo has a README explaining architecture and setup
- Core AI and CRUD logic is covered by automated tests
