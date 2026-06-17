from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable

from django.db import transaction

from .models import DuplicateMatch, DuplicateSignal, Lead


def _pairs_for_group(lead_ids: Iterable[int]) -> list[tuple[int, int]]:
    sorted_ids = sorted(set(lead_ids))
    return [
        (a, b)
        for i, a in enumerate(sorted_ids)
        for b in sorted_ids[i + 1 :]
    ]


def _compute_edges() -> set[tuple[int, int, str]]:
    edges: set[tuple[int, int, str]] = set()

    by_email: dict[str, list[int]] = defaultdict(list)
    by_phone: dict[str, list[int]] = defaultdict(list)
    by_name_postal: dict[tuple[str, str, str], list[int]] = defaultdict(list)

    qs = Lead.objects.values_list(
        "id",
        "normalized_email",
        "normalized_phone",
        "normalized_first_name",
        "normalized_last_name",
        "normalized_postal",
    )
    for lead_id, email, phone, first, last, postal in qs:
        if email:
            by_email[email].append(lead_id)
        if phone:
            by_phone[phone].append(lead_id)
        if first and last and postal:
            by_name_postal[(first, last, postal)].append(lead_id)

    for ids in by_email.values():
        if len(ids) > 1:
            for a, b in _pairs_for_group(ids):
                edges.add((a, b, DuplicateSignal.EMAIL))

    for ids in by_phone.values():
        if len(ids) > 1:
            for a, b in _pairs_for_group(ids):
                edges.add((a, b, DuplicateSignal.PHONE))

    for ids in by_name_postal.values():
        if len(ids) > 1:
            for a, b in _pairs_for_group(ids):
                edges.add((a, b, DuplicateSignal.NAME_POSTAL))

    return edges


@transaction.atomic
def rebuild_duplicate_matches() -> int:
    edges = _compute_edges()
    DuplicateMatch.objects.all().delete()
    DuplicateMatch.objects.bulk_create(
        [
            DuplicateMatch(lead_a_id=a, lead_b_id=b, signal=signal)
            for (a, b, signal) in edges
        ]
    )
    return len(edges)
