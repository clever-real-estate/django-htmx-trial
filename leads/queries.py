from __future__ import annotations

from django.db.models import (
    Case,
    Exists,
    IntegerField,
    OuterRef,
    Q,
    QuerySet,
    Subquery,
    Value,
    When,
)

from .models import DuplicateMatch, DuplicateSignal, Lead, LeadStatus, StatusChange


def _signal_filter(signal: str) -> Q:
    return Q(signal=signal) & (Q(lead_a=OuterRef("pk")) | Q(lead_b=OuterRef("pk")))


def annotated_lead_queryset() -> QuerySet[Lead]:
    latest_note = (
        StatusChange.objects.filter(lead=OuterRef("pk"), note__gt="")
        .order_by("-changed_at")
        .values("note")[:1]
    )
    latest_changed_at = (
        StatusChange.objects.filter(lead=OuterRef("pk"))
        .order_by("-changed_at")
        .values("changed_at")[:1]
    )

    return (
        Lead.objects.select_related("raw")
        .annotate(
            latest_note=Subquery(latest_note),
            latest_changed_at=Subquery(latest_changed_at),
            dup_email=Exists(
                DuplicateMatch.objects.filter(_signal_filter(DuplicateSignal.EMAIL))
            ),
            dup_phone=Exists(
                DuplicateMatch.objects.filter(_signal_filter(DuplicateSignal.PHONE))
            ),
            dup_name_postal=Exists(
                DuplicateMatch.objects.filter(
                    _signal_filter(DuplicateSignal.NAME_POSTAL)
                )
            ),
            duplicate_priority=Case(
                When(Q(dup_email=True) | Q(dup_phone=True), then=Value(0)),
                When(dup_name_postal=True, then=Value(1)),
                default=Value(2),
                output_field=IntegerField(),
            ),
        )
        .order_by("duplicate_priority", "-submitted_at", "-created_at")
    )


def apply_filters(
    qs: QuerySet[Lead], *, status: str = "", duplicate: str = ""
) -> QuerySet[Lead]:
    if status and status in LeadStatus.values:
        qs = qs.filter(status=status)

    strong = Q(dup_email=True) | Q(dup_phone=True)
    weak = Q(dup_name_postal=True)

    if duplicate == "strong":
        qs = qs.filter(strong)
    elif duplicate == "weak":
        qs = qs.filter(weak & ~strong)
    elif duplicate == "any":
        qs = qs.filter(strong | weak)
    elif duplicate == "none":
        qs = qs.filter(~strong & ~weak)

    return qs
