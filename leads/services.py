from __future__ import annotations

from django.contrib.auth.models import AbstractBaseUser
from django.db import transaction

from .models import Lead, StatusChange


@transaction.atomic
def change_lead_status(
    *, lead: Lead, to_status: str, note: str, user: AbstractBaseUser
) -> StatusChange:
    locked = Lead.objects.select_for_update().get(pk=lead.pk)
    change = StatusChange.objects.create(
        lead=locked,
        from_status=locked.status,
        to_status=to_status,
        changed_by=user,
        note=note,
    )
    locked.status = to_status
    locked.save(update_fields=["status", "updated_at"])
    return change
