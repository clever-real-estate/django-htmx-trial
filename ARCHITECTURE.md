# Architecture Notes

## Data model

Four models live in `leads/models.py`.

- `RawLead`. One row per CSV import line. All original fields are stored as `TextField`, plus a `raw_payload` JSON column with the full row as it came in. Effectively immutable; only the importer touches it, and only on re-import. `external_id` carries a `UniqueConstraint`, which is what makes the import idempotent.
- `Lead`. The normalized, canonical lead. `OneToOne` to `RawLead`. Holds normalized email, phone, postal and name, plus `market`, `source`, `submitted_at`, budgets, and `status` (a `LeadStatus` `TextChoices`). A `CheckConstraint` enforces `status` against the enum values at the database level, not just in Python.
- `StatusChange`. Append-only audit row. References the lead and the user (`PROTECT`, so we can't delete a user while their history exists). Stores `from_status`, `to_status`, `note`, `changed_at`. Indexed on `(lead, -changed_at)` to keep the "latest note" subquery cheap.
- `DuplicateMatch`. An undirected edge between two leads. A `CheckConstraint(lead_a < lead_b)` keeps every pair stored exactly once instead of twice. A `UniqueConstraint(lead_a, lead_b, signal)` prevents duplicates of the same signal type between the same pair. Indexed on both ends to keep the `Exists()` lookups in the queue cheap.

### Why a separate `RawLead`

The first question someone asks when a duplicate looks wrong is "what did the raw data actually look like?". Keeping the raw values in a separate table makes the normalization step a clean transform: one `RawLead` in, one `Lead` out. We can re-run the normalizer at any point against the raw row without losing the reviewer's state on the `Lead`. `raw_payload` (the full JSON of the import row) also gives us a place to keep columns we don't currently care about, in case future imports add them.

## Normalization

Pure functions in `leads/normalizers.py`, covered by parametrized unit tests. The functions never raise; invalid input returns `""`.

- **Email**: `lower().strip()` plus a permissive shape check. Gmail dots and `+tag` suffixes are not stripped, because that changes semantics and would create false-positive duplicates.
- **Phone**: `phonenumbers.parse(..., region="US")` to E.164. US is assumed as the default region. If parsing fails, the function returns `""` and the lead simply doesn't participate in the phone signal.
- **Postal**: `strip().upper()`. US ZIP+4 (`80202-1234`) is collapsed to the 5-digit form. That makes the weak duplicate signal a bit more forgiving without losing useful precision.
- **Name**: `strip().lower()` plus whitespace collapse. Only used for matching. The original casing is preserved on `RawLead` and used in the UI.

### Tradeoff: strictness

The pipeline is lenient on purpose. Invalid email or phone is not a fatal import error; the row just doesn't participate in that signal. This trades precision for recall, which makes sense for a review queue. It's better to surface a few extra candidates than to drop a real one. A stricter pipeline would reject rows at import, and would also need a quarantine view to look at them, which is out of scope here.

## Duplicate detection

`rebuild_duplicate_matches()` in `leads/duplicates.py` recomputes the entire `DuplicateMatch` table inside a transaction. The implementation groups leads by normalized email, normalized phone, and the `(first, last, postal)` tuple using `defaultdict`, then emits one edge per pair within each non-singleton group, tagged with the signal type. Empty normalized values are skipped, so they never form a "match group of empties".

The queue uses three `Exists()` subqueries, one per signal type (`dup_email`, `dup_phone`, `dup_name_postal`), to annotate each `Lead`. The row template renders one chip per matched signal, so the reviewer sees which signal triggered (shared email, shared phone, or shared name+ZIP) instead of an opaque "Strong/Weak" badge. The duplicate filter on the queue combines the same three booleans at the database level: `strong = dup_email | dup_phone`, `weak = dup_name_postal & ~strong`. That keeps the queue a single SQL round-trip even when filtered.

### Default ordering

A `duplicate_priority` `Case/When` annotation tags each lead with `0` (any strong signal), `1` (weak only) or `2` (no duplicate). The queue is ordered by `(duplicate_priority asc, submitted_at desc, created_at desc)`, so the leads that most need a human float to the top of page 1, even though they all start at `needs_review`. `Lead.Meta.ordering` stays on the more conservative `(-submitted_at, -created_at)` default for admin and debug contexts; the queue overrides it.

### Tradeoff: precompute vs query-time

Edges are recomputed on every import. For 300 rows that's microseconds. For a million rows it would be the only way to get indexed lookups in the queue. The cost is one full rebuild per import, which is fine for a daily or manual import cadence. At higher write rates I'd switch to incremental upserts scoped to the affected leads. The logic lives in one function (`rebuild_duplicate_matches`) precisely so that swap doesn't ripple through the rest of the app.

## HTMX

One endpoint: `POST /leads/<pk>/status/`. The form is `StatusChangeForm` (`to_status`, `note`) plus a hidden `partial` field telling the view which response shape to render. The form template `_change_status_form.html` is included in three places:

- the queue table row (`partial=queue_row`)
- the main lead header on the detail page (`partial=detail_main`)
- each row in the duplicates list on the detail page (`partial=detail_dupe`)

The form's `hx-target` is `closest [data-status-target]`. Every swap-target wrapper on the page carries that data attribute: `<tr id="lead-row-X" data-status-target>`, `<div id="lead-main-status" data-status-target>`, `<div id="dup-status-X" data-status-target>`. The same form snippet finds the right enclosing element no matter where it's rendered, so there is no per-context wiring on the client.

The `change_lead_status` service in `leads/services.py` writes the `StatusChange` row and updates `Lead.status` in one `transaction.atomic` block. On Postgres this would also acquire a real row lock via `SELECT ... FOR UPDATE`. On SQLite that statement is a no-op, but the `BEGIN IMMEDIATE` write lock on the whole database does the job for our scale.

The view dispatches on `partial`:

- `queue_row` renders `_row.html`, an `<tr>` with the freshly annotated lead (status badge, latest note, duplicate chips). The whole row is swapped in place.
- `detail_main` renders `_main_status_response.html`. The body is the main status block (badge plus form). It also returns two out-of-band fragments: a new `<li hx-swap-oob="afterbegin:#audit-list">` with the audit entry that just got written, so it appears at the top of the audit list without a page reload, and a `<p id="audit-empty" hx-swap-oob="delete">` that removes the "no status changes yet" placeholder if it was still visible.
- `detail_dupe` renders `_dup_status.html`. Only the status badge and form get swapped. The signal chip and name link sit outside the swap target and stay where they are, so a reviewer can run through the duplicates list without losing context on the main lead.

For non-HTMX submits (degraded clients or someone hitting the endpoint directly), the view adds a flash message and redirects back to `HTTP_REFERER` (or to the queue if the header is missing). That way a submit from the detail page lands back on the detail page instead of bouncing to the queue.

The `LoginRequiredMiddleware` from Django 5.1 is enabled globally, so the endpoint inherits its auth gate without any decorators.

The `StatusChange` audit data is surfaced on the lead detail page at `GET /leads/<pk>/`. The detail view shows raw and normalized fields side by side, so a reviewer can see exactly why a lead ended up in a duplicate group. It lists every `DuplicateMatch` edge with the specific signal and a link to the matched lead. It renders the full status history in reverse-chronological order: from/to status badges, who made the change, the timestamp, and the note. Without a surface for it, the audit data the spec asks for would be invisible to the actual reviewer; the detail page is where it shows up.

### Responsive layout

The queue table is wrapped in an `overflow-x-auto` container. The table itself has a responsive minimum width: `min-w-[48rem] md:min-w-0`. Below the `md` breakpoint (768px) it stays at 768px and the wrapper scrolls horizontally so columns don't collapse. At `md` and above the table fits the container naturally. Secondary columns (Market, Source, Last note) are hidden on small screens with `hidden md:table-cell`; they stay in the DOM but disappear from the layout. The primary columns the reviewer needs (Name, Email, Phone, Status, Duplicate, Change) stay visible. The filter form uses `flex flex-wrap items-center` so labels, selects, Apply and Reset all share one horizontal baseline and wrap to a second row on narrow screens. The Email cell uses `max-w-[14rem] break-all` so the long uppercase addresses in the sample data wrap instead of blowing out the column width.

## Query and performance considerations

- The queue query is `Lead.objects.select_related('raw').annotate(latest_note=Subquery(...), latest_changed_at=Subquery(...), dup_email=Exists(...), dup_phone=Exists(...), dup_name_postal=Exists(...), duplicate_priority=Case/When)` ordered by `(duplicate_priority asc, -submitted_at, -created_at)`. One SQL statement plus the pagination `COUNT(*)`. No N+1, no Python-level post-processing of duplicate signals.
- Indexes:
  - `RawLead.external_id` (unique). Drives idempotent imports.
  - `Lead.normalized_email`, `Lead.normalized_phone`. Drive the strong duplicate detection.
  - Composite `(normalized_last_name, normalized_first_name, normalized_postal)`. Drives the weak duplicate detection.
  - Composite `(status, submitted_at)`. Supports the status filter. The default queue ordering is driven by the `duplicate_priority` annotation, not by this index. Under load I'd add a covering index or denormalize duplicate flags onto the row; see the Rollout section.
  - `StatusChange (lead, -changed_at)`. Supports the latest-note subquery.
  - `DuplicateMatch (lead_a, signal)` and `(lead_b, signal)`. Support the `Exists()` annotations.

## What I tested and why

`leads/tests/` has 72 tests.

- `test_normalizers.py` runs parametrized unit tests for every normalizer, covering happy paths and the usual mess (`None`, whitespace-only, invalid formats). High return for a small, fiddly piece of code.
- `test_importer.py` covers idempotency on `external_id`, skip-on-missing-id, invalid-phone tolerance, all three duplicate signals, no-false-positives on empty normalized values, and stale-edge cleanup on re-import.
- `test_auth.py` checks that the login required gate works and that the login page itself is reachable.
- `test_queue.py` confirms the view renders imported leads, paginates at 25, filters by status and by duplicate strength, that the default ordering surfaces strong-duplicate leads even when their `submitted_at` is older, that `duplicate=weak` excludes leads that also have a strong signal, that the row template renders one chip per signal (`email` / `phone` / `name+ZIP`), and that low-priority columns carry the `hidden md:table-cell` mobile-hide classes.
- `test_status_update.py` covers HTMX returning a row partial (not a full page), non-HTMX redirects, the audit trail capturing `from_status`/`to_status`/`note`/`changed_by`, multiple updates creating distinct history rows, invalid status returning 400 with no audit row, anonymous users being redirected to login, `partial=detail_main` returning the main status block plus the OOB audit entry, `partial=detail_dupe` returning only the duplicate's status block (no OOB), and unknown `partial` values falling back to the queue-row shape.
- `test_detail.py` covers the detail page being gated behind login, 404 for unknown leads, raw and normalized values rendering side by side, the audit trail surfacing every status change with its note, the possible-duplicates section linking to each matched lead, and the queue row's name linking to the detail page.

## Production rollout

If this were going to production:

1. Ship the schema in one migration behind a feature flag. Read paths first, then writes.
2. Move off SQLite to Postgres, keeping the same migration files (the ORM handles the differences). `SELECT ... FOR UPDATE` becomes a real row lock, and `DuplicateMatch` constraints get more interesting (partial indexes to ignore empty signals, for example).
3. Replace the "rebuild all duplicate edges on every import" with an incremental recompute scoped to the affected leads.
4. Move the import command behind an authenticated upload view plus a Celery worker, so non-engineers can run it.
5. Decide between hard delete and soft delete for `Lead`. Right now it's `CASCADE` everywhere. In production I'd want soft-deletes at least, to keep the audit trail meaningful.
6. Replace the Tailwind CDN with a real build step, and pin the htmx version.
7. Re-enable the default password validators, and gate `seed_users` on `DEBUG=True` so it can't run the `admin/admin` seed outside local dev.

## What I'd monitor after release

- **Import health.** Rows processed per run, rows skipped (missing `external_id`), rows where `normalized_phone == ""` despite non-empty raw input. That last one is a normalizer-quality signal.
- **Duplicate volume.** Count of `DuplicateMatch` edges per signal type over time. A spike usually means a normalization regression or a vendor change.
- **Queue throughput.** Distribution of leads per status, and time-to-first-status-change. Long tails in `needs_review` are the operational alarm.
- **HTMX endpoint latency** and **4xx/5xx rates** separately. That endpoint is the user-facing surface.
- **Slow query log** on the queue annotation, especially once the indexes are warm and we still see slow plans.
