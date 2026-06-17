# Clever's Django + HTMX Full-Stack Trial

## Getting Started

### Requirements

- Python 3.12 (3.11 also works)
- [`uv`](https://docs.astral.sh/uv/) is recommended. Install with `curl -LsSf https://astral.sh/uv/install.sh | sh`.

### Setup with `uv`

```bash
uv sync --all-extras
uv run python manage.py migrate
uv run python manage.py seed_users
uv run python manage.py import_leads
uv run python manage.py runserver
```

Open <http://127.0.0.1:8000/> and sign in as `reviewer / reviewer`. For the Django admin at `/admin/`, use `admin / admin`.

### Setup with plain `pip`

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
python manage.py migrate
python manage.py seed_users
python manage.py import_leads
python manage.py runserver
```

### Tests and checks

```bash
uv run pytest
uv run python manage.py check
uv run ruff check .
```

Architecture notes live in [`ARCHITECTURE.md`](ARCHITECTURE.md).

## Submission Notes

### What's done

- Authenticated review queue on Django 5.2 with the built-in `LoginRequiredMiddleware`. The `seed_users` command creates `reviewer/reviewer` and `admin/admin` for local review.
- CSV importer (`python manage.py import_leads`) is idempotent. `RawLead.external_id` is `UNIQUE`, and running the command twice on the same file mutates zero rows.
- Normalizers for email, phone (E.164 via `phonenumbers`), postal code and name. Parametrized tests cover messy and missing inputs.
- Duplicate detection stores edges in a `DuplicateMatch` table. Three signals are tracked: exact normalized email and exact normalized phone (treated as strong), plus same normalized name and postal code (weak). A check constraint `lead_a < lead_b` keeps each pair stored once.
- Paginated queue with a status filter, a duplicate-strength filter, and the latest review note annotated in one SQL query, no N+1.
- Queue rows show one chip per matched signal (`email`, `phone`, `name+ZIP`), so reviewers can see why a lead was flagged rather than just that it was flagged.
- Default sort puts strong-duplicate leads first, then weak, then by `submitted_at desc`. Even though every lead starts at `needs_review`, the ambiguous ones land on page 1.
- Responsive layout. On phone widths, Market, Source and Last-note columns are hidden, and the table scrolls horizontally inside its own container. The filter bar wraps to a second line if it has to.
- HTMX status updates go through one endpoint, `POST /leads/<pk>/status/`. The form template is reused in three places: the queue row, the main lead header on the detail page, and each row in the duplicates list on the detail page. Each form has a hidden `partial` field, and the view picks the right response shape from it. The form's `hx-target` is `closest [data-status-target]`, so the same template finds the right wrapper to swap depending on where it was rendered. Every status change writes a `StatusChange` row in the same transaction.
- Lead detail page at `/leads/<pk>/` shows the audit trail (from/to status, who, when, note), raw vs. normalized values side by side, and the list of possible duplicates with a link to each match. Changing the main lead's status from the detail page updates the status block in place and prepends a new audit entry to the list using an HTMX OOB swap. Changing a duplicate's status only swaps that one row, so a reviewer can go through every match without leaving the page. The lead name in the queue links here.
- 72 tests covering normalizers, importer, auth gate, queue rendering, default ordering, mobile layout, the three HTMX response shapes, and the detail page.

### Tradeoffs (also in ARCHITECTURE.md)

- **Duplicate matches are fully rebuilt on every import.** Fine for 300 rows. At scale I'd switch to an incremental update that only recomputes edges for the leads that changed.
- **No "merge duplicates" workflow.** A reviewer can mark a lead as `duplicate`, but the data model doesn't capture which lead is the canonical one. It also has no way to move data (budget edits, future notes) from the rejected lead onto the survivor, or to reconcile fields that disagree (different phone formats, different budgets, and so on). Acceptable for a trial of this scope. In production, marking a lead as duplicate without a merge step means losing data, so this is the biggest UX gap.
- **No queue caching.** The annotated queryset runs on every page load. With Postgres and warm index cache that's fast enough. I'd only add caching after profiling showed it was a problem.
- **Default Django `User` model.** The textbook advice is to define a custom user model on day one because swapping later is painful. With no extra user fields needed here, I skipped it.
- **Tailwind via the Play CDN script.** Convenient for a trial: no Node, no build step. In production I'd use the standalone Tailwind CLI or `django-tailwind` to ship one pre-built CSS file.

### What I'd improve with more time

- **Lead merge with per-field reconciliation.** This is the most important thing missing. When a reviewer confirms two or more leads are the same person, they should be able to merge them into one canonical record with a side-by-side picker. For each field (name, email, phone, postal code, market, source, budget min/max, submitted_at, notes) the reviewer would pick which source wins, or type a custom value. The losing leads would stay in the database with a FK to the survivor so the audit trail and raw data are preserved. The current `duplicate` status is a placeholder: it captures the signal but not the resolution. Rough schema: a `merged_into` self-FK on `Lead`, and a `MergeEvent` model parallel to `StatusChange` that records the reviewer, timestamp, and per-field source decisions. UI: a "Merge with…" button next to each entry in the duplicates list on the detail page, opening an HTMX form with a two-column picker.
- Confirm dialog and a required note when marking `rejected` or `qualified`. Right now the note is optional even for terminal statuses, so an accidental click loses information.
- Recompute duplicate edges incrementally when a lead changes, instead of rebuilding the whole graph.
- Toast on successful status change, via an OOB swap into a fixed container at the top of the page.
- Split settings into dev/test/prod profiles and move production to Postgres. `SELECT ... FOR UPDATE` is a no-op on SQLite, so the row-lock in `change_lead_status` only really matters once we're on a real database.
- Turn the default password validators back on in production, and gate `seed_users` on `DEBUG=True` so the `admin/admin` pair can't be created outside local dev.

### Commands reviewers should run

```bash
uv sync --all-extras
uv run python manage.py migrate
uv run python manage.py seed_users
uv run python manage.py import_leads
uv run python manage.py runserver
uv run pytest         # 72 tests
```

---

Welcome to Clever's full-stack coding challenge. You'll build a small but complete web application using **Python, Django, and HTMX**.

The goal is to assess how you build with Django conventions, server-rendered interactivity, data-heavy product workflows, and clear architectural judgment. This is intentionally not a React or single-page application exercise.

## The Challenge

Build a lead intake review queue where authenticated users can import messy lead data, normalize it, identify possible duplicates, and move leads through a simple review workflow without a separate API or client-side SPA.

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

1. Fork this repository.
2. Build your Django application in the fork.
3. Include setup instructions and architecture notes.
4. Open a pull request back to this repository.
5. Email your recruiter point of contact.

Questions? Reach out to your Clever recruiting contact.
