from __future__ import annotations

import csv
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from django.db import transaction

from .duplicates import rebuild_duplicate_matches
from .models import Lead, RawLead
from .normalizers import (
    normalize_email,
    normalize_name,
    normalize_phone,
    normalize_postal,
)


@dataclass
class ImportStats:
    rows_seen: int = 0
    raw_created: int = 0
    raw_updated: int = 0
    leads_created: int = 0
    leads_updated: int = 0
    skipped_no_external_id: int = 0


def _parse_int(value: str | None) -> int | None:
    if value is None:
        return None
    value = value.strip()
    if not value:
        return None
    try:
        return int(value)
    except ValueError:
        return None


def _parse_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    value = value.strip()
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _normalize_row(row: dict) -> dict:
    return {
        "normalized_first_name": normalize_name(row.get("first_name")),
        "normalized_last_name": normalize_name(row.get("last_name")),
        "normalized_email": normalize_email(row.get("email")),
        "normalized_phone": normalize_phone(row.get("phone")),
        "normalized_postal": normalize_postal(row.get("postal_code")),
        "market": (row.get("market") or "").strip(),
        "source": (row.get("source") or "").strip(),
        "submitted_at": _parse_datetime(row.get("submitted_at")),
        "budget_min": _parse_int(row.get("budget_min")),
        "budget_max": _parse_int(row.get("budget_max")),
    }


@transaction.atomic
def import_rows(rows: Iterable[dict]) -> ImportStats:
    stats = ImportStats()
    for row in rows:
        stats.rows_seen += 1
        external_id = (row.get("external_id") or "").strip()
        if not external_id:
            stats.skipped_no_external_id += 1
            continue

        raw_defaults = {
            "first_name": row.get("first_name") or "",
            "last_name": row.get("last_name") or "",
            "email": row.get("email") or "",
            "phone": row.get("phone") or "",
            "postal_code": row.get("postal_code") or "",
            "market": row.get("market") or "",
            "source": row.get("source") or "",
            "submitted_at": row.get("submitted_at") or "",
            "budget_min": row.get("budget_min") or "",
            "budget_max": row.get("budget_max") or "",
            "notes": row.get("notes") or "",
            "raw_payload": dict(row),
        }
        raw_lead, created = RawLead.objects.update_or_create(
            external_id=external_id, defaults=raw_defaults
        )
        if created:
            stats.raw_created += 1
        else:
            stats.raw_updated += 1

        lead_defaults = _normalize_row(row)
        _, lead_created = Lead.objects.update_or_create(
            raw=raw_lead, defaults=lead_defaults
        )
        if lead_created:
            stats.leads_created += 1
        else:
            stats.leads_updated += 1

    rebuild_duplicate_matches()
    return stats


def import_csv(path: str | Path) -> ImportStats:
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        return import_rows(list(reader))
