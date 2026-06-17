import pytest
from django.urls import reverse

from leads.importer import import_rows
from leads.models import LeadStatus


@pytest.mark.django_db
class TestQueueView:
    def test_renders_imported_leads(self, auth_client, make_row):
        import_rows([make_row(external_id=f"x-{i}") for i in range(3)])
        response = auth_client.get(reverse("leads:queue"))
        assert response.status_code == 200
        assert b"x-0" in response.content
        assert b"x-2" in response.content

    def test_pagination_limits_per_page(self, auth_client, make_row):
        import_rows([make_row(external_id=f"x-{i}") for i in range(30)])
        response = auth_client.get(reverse("leads:queue"))
        assert response.status_code == 200
        assert response.content.count(b'id="lead-row-') == 25

    def test_filter_by_status(self, auth_client, make_row):
        import_rows([make_row(external_id=f"x-{i}") for i in range(3)])
        from leads.models import Lead

        first = Lead.objects.first()
        first.status = LeadStatus.QUALIFIED
        first.save(update_fields=["status"])

        response = auth_client.get(reverse("leads:queue"), {"status": "qualified"})
        assert response.status_code == 200
        assert response.content.count(b'id="lead-row-') == 1

    def test_filter_by_strong_duplicate(self, auth_client, make_row):
        import_rows(
            [
                make_row(external_id="a", email="dup@example.com", phone="3035550111"),
                make_row(external_id="b", email="dup@example.com", phone="3035550222"),
                make_row(external_id="c", email="other@example.com", phone="3035550333"),
            ]
        )
        response = auth_client.get(reverse("leads:queue"), {"duplicate": "strong"})
        assert response.status_code == 200
        assert response.content.count(b'id="lead-row-') == 2

    def test_low_priority_columns_hidden_on_small_screens(self, auth_client, make_row):
        import_rows([make_row(external_id="x-0")])
        body = auth_client.get(reverse("leads:queue")).content
        # Market/Source/Last note cells are tagged for mobile-hide via Tailwind.
        assert body.count(b"hidden md:table-cell") >= 6  # 3 <th> + 3 <td>
        # Horizontal scroll wrapper around the table.
        assert b"overflow-x-auto" in body
        assert b"min-w-[48rem]" in body

    def test_renders_specific_duplicate_signals(self, auth_client, make_row):
        import_rows(
            [
                make_row(
                    external_id="a",
                    email="shared@example.com",
                    phone="3035550111",
                    first_name="Avery",
                    last_name="Stone",
                    postal_code="80202",
                ),
                make_row(
                    external_id="b",
                    email="shared@example.com",
                    phone="3035550222",
                    first_name="Avery",
                    last_name="Stone",
                    postal_code="80202",
                ),
            ]
        )
        response = auth_client.get(reverse("leads:queue"))
        body = response.content
        assert b">email<" in body
        assert b">name+ZIP<" in body
        assert b">phone<" not in body

    def test_default_ordering_puts_duplicates_first(self, auth_client, make_row):
        import_rows(
            [
                make_row(
                    external_id="lonely-old",
                    email="lonely1@example.com",
                    phone="3035550001",
                    first_name="Quinn",
                    last_name="Doe",
                    postal_code="90210",
                    submitted_at="2026-06-01T00:00:00Z",
                ),
                make_row(
                    external_id="lonely-new",
                    email="lonely2@example.com",
                    phone="3035550002",
                    first_name="River",
                    last_name="Doe",
                    postal_code="90211",
                    submitted_at="2026-06-15T00:00:00Z",
                ),
                make_row(
                    external_id="strong-a",
                    email="dup@example.com",
                    phone="3035550111",
                    first_name="Sky",
                    last_name="Adams",
                    postal_code="10001",
                    submitted_at="2026-05-01T00:00:00Z",
                ),
                make_row(
                    external_id="strong-b",
                    email="dup@example.com",
                    phone="3035550222",
                    first_name="Sage",
                    last_name="Beck",
                    postal_code="10002",
                    submitted_at="2026-05-15T00:00:00Z",
                ),
            ]
        )
        body = auth_client.get(reverse("leads:queue")).content.decode()
        pos = {key: body.find(key) for key in ("strong-a", "strong-b", "lonely-old", "lonely-new")}
        # Both strong leads must precede both lonely leads, even though lonelies are newer.
        assert pos["strong-a"] < pos["lonely-old"]
        assert pos["strong-b"] < pos["lonely-old"]
        assert pos["strong-a"] < pos["lonely-new"]
        assert pos["strong-b"] < pos["lonely-new"]
        # Within each group, newer submitted_at comes first.
        assert pos["strong-b"] < pos["strong-a"]
        assert pos["lonely-new"] < pos["lonely-old"]

    def test_filter_weak_excludes_strong(self, auth_client, make_row):
        import_rows(
            [
                make_row(
                    external_id="a",
                    email="x@example.com",
                    phone="3035550101",
                    first_name="Avery",
                    last_name="Stone",
                    postal_code="80202",
                ),
                make_row(
                    external_id="b",
                    email="y@example.com",
                    phone="3035550202",
                    first_name="Avery",
                    last_name="Stone",
                    postal_code="80202",
                ),
                make_row(
                    external_id="c",
                    email="x@example.com",
                    phone="3035550303",
                    first_name="Morgan",
                    last_name="Lee",
                    postal_code="78701",
                ),
            ]
        )
        response = auth_client.get(reverse("leads:queue"), {"duplicate": "weak"})
        body = response.content
        assert response.status_code == 200
        # Only lead "b" has name+postal duplicate without any strong (email/phone) signal.
        # Lead "a" shares email with "c" → already strong; "c" shares email with "a" → strong.
        assert body.count(b'id="lead-row-') == 1
