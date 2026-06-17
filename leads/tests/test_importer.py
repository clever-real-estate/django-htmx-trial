import pytest

from leads.importer import import_rows
from leads.models import DuplicateMatch, DuplicateSignal, Lead, RawLead


def _row(**overrides):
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


@pytest.mark.django_db
class TestImporter:
    def test_creates_raw_and_normalized_lead(self):
        stats = import_rows([_row()])
        assert stats.raw_created == 1
        assert stats.leads_created == 1
        lead = Lead.objects.get()
        assert lead.normalized_email == "avery@example.com"
        assert lead.normalized_phone == "+13035550148"
        assert lead.normalized_postal == "80202"
        assert lead.market == "Denver"
        assert lead.submitted_at is not None

    def test_idempotent_on_external_id(self):
        import_rows([_row()])
        stats = import_rows([_row(first_name="Updated")])
        assert stats.raw_created == 0
        assert stats.raw_updated == 1
        assert stats.leads_updated == 1
        assert RawLead.objects.count() == 1
        assert Lead.objects.count() == 1
        assert RawLead.objects.get().first_name == "Updated"

    def test_rows_without_external_id_are_skipped(self):
        stats = import_rows([_row(external_id=""), _row(external_id="ok")])
        assert stats.skipped_no_external_id == 1
        assert stats.raw_created == 1
        assert RawLead.objects.filter(external_id="ok").exists()

    def test_invalid_phone_does_not_crash(self):
        stats = import_rows([_row(phone="not-a-phone")])
        assert stats.leads_created == 1
        assert Lead.objects.get().normalized_phone == ""

    def test_duplicate_email_creates_edge(self):
        import_rows(
            [
                _row(external_id="a", email="Same@Example.com", phone="3035550101"),
                _row(external_id="b", email="same@example.com", phone="3035550202"),
            ]
        )
        edges = DuplicateMatch.objects.filter(signal=DuplicateSignal.EMAIL)
        assert edges.count() == 1

    def test_duplicate_phone_creates_edge(self):
        import_rows(
            [
                _row(external_id="a", email="a@example.com", phone="(303) 555-0148"),
                _row(external_id="b", email="b@example.com", phone="303.555.0148"),
            ]
        )
        edges = DuplicateMatch.objects.filter(signal=DuplicateSignal.PHONE)
        assert edges.count() == 1

    def test_name_postal_creates_weak_edge(self):
        import_rows(
            [
                _row(
                    external_id="a",
                    first_name="Avery",
                    last_name="Stone",
                    postal_code="80202",
                    email="a@example.com",
                    phone="3035550101",
                ),
                _row(
                    external_id="b",
                    first_name="avery",
                    last_name="STONE",
                    postal_code="80202",
                    email="b@example.com",
                    phone="3035550202",
                ),
            ]
        )
        edges = DuplicateMatch.objects.filter(signal=DuplicateSignal.NAME_POSTAL)
        assert edges.count() == 1

    def test_no_false_positive_on_empty_normalized_values(self):
        import_rows(
            [
                _row(external_id="a", email="", phone="bogus", first_name="", last_name=""),
                _row(external_id="b", email="", phone="garbage", first_name="", last_name=""),
            ]
        )
        assert DuplicateMatch.objects.count() == 0

    def test_rebuild_replaces_stale_edges(self):
        import_rows(
            [
                _row(
                    external_id="a",
                    first_name="Avery",
                    last_name="Stone",
                    postal_code="80202",
                    email="x@example.com",
                    phone="3035550101",
                ),
                _row(
                    external_id="b",
                    first_name="Morgan",
                    last_name="Lee",
                    postal_code="78701",
                    email="x@example.com",
                    phone="3035550202",
                ),
            ]
        )
        assert DuplicateMatch.objects.filter(signal=DuplicateSignal.EMAIL).count() == 1
        import_rows(
            [
                _row(
                    external_id="b",
                    first_name="Morgan",
                    last_name="Lee",
                    postal_code="78701",
                    email="different@example.com",
                    phone="3035550202",
                )
            ]
        )
        assert DuplicateMatch.objects.count() == 0
