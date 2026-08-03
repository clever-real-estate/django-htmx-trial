# Clever's Django + HTMX Full-Stack Trial

Welcome to Clever's full-stack coding challenge. You'll build a small but complete web application using **Python, Django, and HTMX**.

The goal is to assess how you build with Django conventions, server-rendered interactivity, data-heavy product workflows, and clear architectural judgment. This is intentionally not a React or single-page application exercise.

## The Challenge

Build a lead intake review queue where authenticated users can import messy lead data, normalize it, identify possible duplicates, and move leads through a simple review workflow without a separate API or client-side SPA.

### Business Context

Clever receives prospective customer leads from several sources, including website forms, partner feeds, referrals, and manual CSV uploads. Those sources are valuable, but they are not perfectly clean: the same person may submit more than once, different systems may format contact information differently, and some leads may arrive with incomplete or invalid fields.

The review workflow should help an internal team decide which leads deserve follow-up, which records are likely duplicates, and which records need more context before action. The goal is not to build a flawless matching engine. The goal is to preserve enough raw data to explain import decisions, normalize the fields that matter for comparison, surface likely duplicates clearly, and keep reviewer actions auditable.

This is designed as a half-day senior screen. We expect candidates to use modern tools, including AI assistants if they want to. The bar is therefore not "can you generate CRUD code"; the bar is whether the finished application is understandable, correct, tested, and built with good engineering judgment.

## Requirements

### 1. Django Application

- Create a new Django application from scratch.
- Use Python 3.11+ and a recent supported Django version.
- Use SQLite by default so reviewers can run the project locally without external services.
- Include clear setup instructions in your README.

### 2. Authentication

- Use Django's built-in authentication system.
- A sign-in page must gate access to the rest of the app.
- Users who are not signed in should be redirected to sign in.
- No sign-up flow is needed. Seed one or more users for local review.

### 3. Lead Import

- Import leads from the provided `leads.csv` into your database.
- Do not read `leads.csv` at request time.
- Provide a repeatable import path, such as a Django management command, data migration, or documented fixture load.
- Preserve enough raw import data to debug how each normalized lead was created.
- Handle duplicate imports or repeated setup commands gracefully.

### 4. Normalization

Normalize imported lead data before review. At minimum:

- Normalize email addresses for comparison.
- Normalize phone numbers into a consistent format.
- Normalize postal codes into a consistent uppercase format.
- Preserve the original raw values for reviewer visibility.
- Handle missing or invalid values without crashing the import.

You may decide how strict the normalization should be. Explain the tradeoffs in your architecture notes.

### 5. Duplicate Detection

Identify possible duplicate leads using reasonable heuristics. At minimum:

- Exact normalized email match should be considered a strong duplicate signal.
- Exact normalized phone match should be considered a strong duplicate signal.
- Same normalized name and postal code should be considered a weaker duplicate signal.
- A lead may have zero, one, or multiple possible duplicates.

You do not need to build a perfect matching system. We care more about your data model, queries, and explanation of tradeoffs than about inventing flawless fuzzy matching.

### 6. Lead Review Queue

- Display leads in a paginated review queue.
- Each lead row or card should show:
  - Name
  - Email
  - Phone
  - Market
  - Source
  - Current status
  - Duplicate signal, if any
  - Most recent review note or status-change reason, if any
- Support filtering by status and duplicate state.
- Avoid obvious N+1 query patterns when rendering the queue.

### 7. Workflow Updates With HTMX

Use Django templates and HTMX to update lead workflow state without a full page reload.

At minimum, reviewers must be able to:

- Mark a lead as `needs_review`.
- Mark a lead as `duplicate`.
- Mark a lead as `qualified`.
- Mark a lead as `rejected`.
- Add a short reason or note when changing status.

Persist status changes in the database. Keep an audit trail that records who changed the status, when they changed it, the previous status, the new status, and the optional note.

### 8. Data Modeling and Constraints

- Use model relationships and database constraints where appropriate.
- Avoid relying only on Python code for data integrity.
- Make import idempotency, duplicate matching, status history, and reviewer attribution understandable from the schema.
- Use indexes where they materially help the review queue or duplicate checks.

### 9. Frontend

- Use Django templates and HTMX.
- Do not use React, Vue, Angular, Svelte, Next.js, or a client-side SPA architecture.
- The UI should be clean, readable, and usable on mobile and desktop.

### 10. Testing

Include meaningful tests for the core behavior:

- Authentication gates protected views.
- Lead import works and is repeatable.
- Normalization handles messy input.
- Duplicate detection catches the required duplicate signals.
- The review queue is paginated and filterable.
- HTMX status updates persist changes and return the relevant partial UI.
- Status changes create audit trail entries.

### 11. Architecture Notes

Include a short `ARCHITECTURE.md` or an equivalent section in your README covering:

- Data model choices.
- Normalization and duplicate-detection tradeoffs.
- How HTMX updates are structured.
- Query and performance considerations.
- What you tested and why.
- How you would roll this out safely in production.
- What you would monitor after release.

### 12. Submission Notes

Include a final README section titled `Submission Notes`. Submissions missing this section may be considered incomplete.

In that section, include:

- Anything unfinished.
- Any tradeoffs you made.
- Any commands reviewers should run.
- Anything you would improve with more time.

## Data Provided

| File | Purpose |
|------|---------|
| `leads.csv` | Messy synthetic lead data to import, normalize, deduplicate, and review |

The provided data intentionally contains casing differences, phone-number formatting differences, missing fields, invalid values, and possible duplicates. Treat those rough edges as part of the exercise.

## What We're Looking For

| Area | What to demonstrate |
|------|---------------------|
| Django fundamentals | Idiomatic models, views, templates, URLs, forms, auth, migrations |
| Data modeling | Relationships, constraints, import idempotency, duplicate signals, audit history |
| Query quality | Pagination, filtering, annotations or prefetches where useful, no obvious N+1s |
| HTMX integration | Server-rendered partial updates without a SPA or custom API layer |
| Testing | Focused tests that prove core behavior and edge cases |
| Architecture judgment | Clear tradeoffs, rollout thinking, operational awareness |
| Communication | Reviewer-friendly README, setup instructions, and honest notes |

## Suggested Time

Plan for a focused half day. If you run out of time, do not hide it. Leave clear notes describing what works, what is incomplete, and what you would do next.

## Submission

1. Do not fork this repository for your submission.
2. Create a new private repository for your work. You may either create it from this repository as a template, or clone this repository locally and push the starter code to a new private repository.
3. Invite `mikejaffe`, `rymccue`, and `brianCTRL` to the private repository.
4. Build your Django application in your private repository.
5. Include setup instructions and architecture notes.
6. Open a pull request inside your private repository for reviewers to inspect.
7. Email your recruiter point of contact with the private repository and pull request links.

Questions? Reach out to your Clever recruiting contact.
