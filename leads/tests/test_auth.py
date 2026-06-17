import pytest
from django.urls import reverse


@pytest.mark.django_db
class TestAuthGate:
    def test_anonymous_redirected_to_login(self, client):
        response = client.get(reverse("leads:queue"))
        assert response.status_code == 302
        assert "/accounts/login/" in response["Location"]

    def test_authenticated_sees_queue(self, auth_client):
        response = auth_client.get(reverse("leads:queue"))
        assert response.status_code == 200

    def test_login_page_is_public(self, client):
        response = client.get("/accounts/login/")
        assert response.status_code == 200
