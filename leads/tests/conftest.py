import pytest
from django.contrib.auth import get_user_model

from leads.importer import import_rows


@pytest.fixture
def reviewer(db):
    return get_user_model().objects.create_user(
        username="reviewer", password="reviewer", email="r@example.com"
    )


@pytest.fixture
def auth_client(client, reviewer):
    client.force_login(reviewer)
    return client


def _make_row(**overrides):
    base = {
        "external_id": "web-1",
        "first_name": "Avery",
        "last_name": "Stone",
        "email": "avery@example.com",
        "phone": "(303) 555-0148",
        "postal_code": "80202",
        "market": "Denver",
        "source": "Website",
        "submitted_at": "2026-05-18T09:14:00Z",
        "budget_min": "450000",
        "budget_max": "650000",
        "notes": "",
    }
    base.update(overrides)
    return base


@pytest.fixture
def make_row():
    return _make_row


@pytest.fixture
def seeded_lead(db):
    stats = import_rows([_make_row()])
    assert stats.leads_created == 1
    from leads.models import Lead
    return Lead.objects.get()
