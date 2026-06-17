import pytest
from django.urls import reverse

from leads.importer import import_rows
from leads.models import Lead, LeadStatus
from leads.services import change_lead_status


@pytest.mark.django_db
class TestLeadDetail:
    def test_anonymous_redirected_to_login(self, client, seeded_lead):
        response = client.get(reverse("leads:detail", args=[seeded_lead.id]))
        assert response.status_code == 302
        assert "/accounts/login/" in response["Location"]

    def test_404_for_unknown_lead(self, auth_client):
        response = auth_client.get(reverse("leads:detail", args=[99999]))
        assert response.status_code == 404

    def test_shows_raw_and_normalized_values(self, auth_client, seeded_lead):
        body = auth_client.get(reverse("leads:detail", args=[seeded_lead.id])).content
        assert b"Raw values" in body
        assert b"Normalized values" in body
        assert b"avery@example.com" in body
        assert b"+13035550148" in body
        assert seeded_lead.raw.external_id.encode() in body

    def test_audit_trail_shows_each_status_change(
        self, auth_client, seeded_lead, reviewer
    ):
        change_lead_status(
            lead=seeded_lead,
            to_status=LeadStatus.DUPLICATE,
            note="Looks like web-1002",
            user=reviewer,
        )
        change_lead_status(
            lead=seeded_lead,
            to_status=LeadStatus.QUALIFIED,
            note="Resolved offline",
            user=reviewer,
        )

        body = auth_client.get(reverse("leads:detail", args=[seeded_lead.id])).content
        assert b"Looks like web-1002" in body
        assert b"Resolved offline" in body
        assert body.count(b"reviewer") >= 2  # one per audit entry
        assert b"Audit trail" in body

    def test_audit_trail_empty_state(self, auth_client, seeded_lead):
        body = auth_client.get(reverse("leads:detail", args=[seeded_lead.id])).content
        assert b"No status changes yet" in body

    def test_lists_possible_duplicates_with_links(self, auth_client, make_row):
        import_rows(
            [
                make_row(external_id="a", email="dup@example.com", phone="3035550101"),
                make_row(
                    external_id="b",
                    email="dup@example.com",
                    phone="3035550202",
                    first_name="Other",
                    last_name="Person",
                ),
            ]
        )
        lead_a = Lead.objects.get(raw__external_id="a")
        lead_b = Lead.objects.get(raw__external_id="b")

        body = auth_client.get(reverse("leads:detail", args=[lead_a.id])).content
        assert reverse("leads:detail", args=[lead_b.id]).encode() in body
        assert b"Other" in body
        assert b">email<" in body

    def test_no_duplicates_shows_empty_state(self, auth_client, seeded_lead):
        body = auth_client.get(reverse("leads:detail", args=[seeded_lead.id])).content
        assert b"No duplicates detected" in body

    def test_queue_row_links_to_detail(self, auth_client, seeded_lead):
        body = auth_client.get(reverse("leads:queue")).content
        assert reverse("leads:detail", args=[seeded_lead.id]).encode() in body
