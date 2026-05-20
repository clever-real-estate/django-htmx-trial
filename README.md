# Clever's Django + HTMX Full-Stack Trial

Welcome to Clever's full-stack coding challenge. You'll build a small but complete web application using **Python, Django, and HTMX**.

The goal is to assess how you build with Django conventions, server-rendered interactivity, database-backed product behavior, and clear architectural judgment. This is intentionally not a React or single-page application exercise.

## The Challenge

Build a photo gallery application where authenticated users can browse and like photos without a separate API or client-side SPA.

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

### 3. Photo Import

- Seed the photos from the provided `photos.csv` into your database.
- Do not read `photos.csv` at request time.
- Provide a repeatable import path, such as a Django management command, data migration, or documented fixture load.

### 4. Photo Gallery

- Display photos in a paginated "All Photos" view.
- Each photo card should show:
  - The photo image using the `src.medium` URL
  - The photographer's name
  - A link icon plus the photo's source URL
  - A like button with the current like count
- Use the provided SVG assets where appropriate.
- Use the Clever brand color `#0075EB` where it fits the design.

### 5. Like Functionality With HTMX

- Signed-in users can like and unlike any photo.
- Likes must update without a full page reload using HTMX.
- Like counts must persist in the database.
- Each user can like a photo only once.
- Enforce the one-like-per-user rule at the database level, not only in Python code.

### 6. Query and Data Quality

- Avoid obvious N+1 query patterns when rendering the gallery.
- Use model relationships and query annotations where appropriate.
- Handle duplicate imports or repeated setup commands gracefully.

### 7. Frontend

- Use Django templates and HTMX.
- Do not use React, Vue, Angular, Svelte, Next.js, or a client-side SPA architecture.
- The UI should be clean, readable, and usable on mobile and desktop.

### 8. Testing

Include meaningful tests for the core behavior:

- Authentication gates protected views
- Photo import or seed behavior
- Gallery pagination
- Like and unlike behavior
- Duplicate likes are prevented
- HTMX responses update the relevant partial UI

### 9. Architecture Notes

Include a short `ARCHITECTURE.md` or an equivalent section in your README covering:

- Data model choices
- How HTMX updates are structured
- Query and performance considerations
- What you tested and why
- How you would roll this out safely in production
- What you would monitor after release

### 10. Submission Notes

Include a final README section titled `Submission Notes`. Submissions missing this section may be considered incomplete.

In that section, include:

- Anything unfinished
- Any tradeoffs you made
- Any commands reviewers should run
- Anything you would improve with more time

## Assets Provided

| File | Purpose |
|------|---------|
| `photos.csv` | Photo data to seed into your database |
| `assets/logo.svg` | Clever "Ci" logo for navigation or header use |
| `assets/links.svg` | Link icon for each photo card |
| `assets/star-fill.svg` | Filled star shown when a photo is liked |
| `assets/star-line.svg` | Outline star shown when a photo is not liked |

## What We're Looking For

| Area | What to demonstrate |
|------|---------------------|
| Django fundamentals | Idiomatic models, views, templates, URLs, forms, auth, migrations |
| Data modeling | Relationships, constraints, import idempotency, query efficiency |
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
