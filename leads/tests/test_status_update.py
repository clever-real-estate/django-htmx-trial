import pytest
from django.urls import reverse

from leads.models import LeadStatus, StatusChange


@pytest.mark.django_db
class TestStatusUpdate:
    def test_htmx_update_returns_row_partial(self, auth_client, seeded_lead):
        response = auth_client.post(
            reverse("leads:update_status", args=[seeded_lead.id]),
            {"to_status": LeadStatus.QUALIFIED, "note": "Looks good"},
            HTTP_HX_REQUEST="true",
        )
        assert response.status_code == 200
        assert f'id="lead-row-{seeded_lead.id}"'.encode() in response.content
        assert b"Looks good" in response.content
        assert b"<html" not in response.content[:100].lower()

    def test_non_htmx_update_redirects(self, auth_client, seeded_lead):
        response = auth_client.post(
            reverse("leads:update_status", args=[seeded_lead.id]),
            {"to_status": LeadStatus.QUALIFIED, "note": ""},
        )
        assert response.status_code == 302
        assert response["Location"] == reverse("leads:queue")

    def test_persists_status_and_audit_trail(self, auth_client, seeded_lead, reviewer):
        auth_client.post(
            reverse("leads:update_status", args=[seeded_lead.id]),
            {"to_status": LeadStatus.QUALIFIED, "note": "Looks good"},
            HTTP_HX_REQUEST="true",
        )
        seeded_lead.refresh_from_db()
        assert seeded_lead.status == LeadStatus.QUALIFIED

        change = StatusChange.objects.get(lead=seeded_lead)
        assert change.from_status == LeadStatus.NEEDS_REVIEW
        assert change.to_status == LeadStatus.QUALIFIED
        assert change.note == "Looks good"
        assert change.changed_by == reviewer

    def test_multiple_updates_keep_full_history(self, auth_client, seeded_lead):
        for to_status, note in [
            (LeadStatus.DUPLICATE, "Same email as x-2"),
            (LeadStatus.QUALIFIED, "Resolved offline"),
        ]:
            auth_client.post(
                reverse("leads:update_status", args=[seeded_lead.id]),
                {"to_status": to_status, "note": note},
                HTTP_HX_REQUEST="true",
            )

        history = list(
            StatusChange.objects.filter(lead=seeded_lead).order_by("changed_at")
        )
        assert [h.to_status for h in history] == [
            LeadStatus.DUPLICATE,
            LeadStatus.QUALIFIED,
        ]
        assert history[0].from_status == LeadStatus.NEEDS_REVIEW
        assert history[1].from_status == LeadStatus.DUPLICATE

    def test_invalid_status_rejected(self, auth_client, seeded_lead):
        response = auth_client.post(
            reverse("leads:update_status", args=[seeded_lead.id]),
            {"to_status": "bogus", "note": ""},
            HTTP_HX_REQUEST="true",
        )
        assert response.status_code == 400
        seeded_lead.refresh_from_db()
        assert seeded_lead.status == LeadStatus.NEEDS_REVIEW
        assert StatusChange.objects.filter(lead=seeded_lead).count() == 0

    def test_anonymous_cannot_update(self, client, seeded_lead):
        response = client.post(
            reverse("leads:update_status", args=[seeded_lead.id]),
            {"to_status": LeadStatus.QUALIFIED, "note": ""},
        )
        assert response.status_code == 302
        assert "/accounts/login/" in response["Location"]

    def test_htmx_partial_detail_main_returns_main_with_oob_audit(
        self, auth_client, seeded_lead
    ):
        response = auth_client.post(
            reverse("leads:update_status", args=[seeded_lead.id]),
            {
                "to_status": LeadStatus.QUALIFIED,
                "note": "Looks good",
                "partial": "detail_main",
            },
            HTTP_HX_REQUEST="true",
        )
        assert response.status_code == 200
        body = response.content
        assert b'id="lead-main-status"' in body
        assert b'data-status-target' in body
        assert b'hx-swap-oob="afterbegin:#audit-list"' in body
        assert b"Looks good" in body
        assert b'id="audit-empty"' in body
        assert b'hx-swap-oob="delete"' in body

    def test_htmx_partial_detail_dupe_returns_only_dup_status(
        self, auth_client, seeded_lead
    ):
        response = auth_client.post(
            reverse("leads:update_status", args=[seeded_lead.id]),
            {
                "to_status": LeadStatus.DUPLICATE,
                "note": "Same as lead A",
                "partial": "detail_dupe",
            },
            HTTP_HX_REQUEST="true",
        )
        assert response.status_code == 200
        body = response.content
        assert f'id="dup-status-{seeded_lead.id}"'.encode() in body
        assert b'data-status-target' in body
        assert b'hx-swap-oob' not in body  # no OOB on dupe response
        assert b'id="lead-main-status"' not in body

    def test_invalid_partial_falls_back_to_queue_row(
        self, auth_client, seeded_lead
    ):
        response = auth_client.post(
            reverse("leads:update_status", args=[seeded_lead.id]),
            {
                "to_status": LeadStatus.QUALIFIED,
                "note": "",
                "partial": "bogus_partial",
            },
            HTTP_HX_REQUEST="true",
        )
        assert response.status_code == 200
        assert f'id="lead-row-{seeded_lead.id}"'.encode() in response.content
