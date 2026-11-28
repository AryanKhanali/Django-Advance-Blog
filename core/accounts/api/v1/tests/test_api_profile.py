import pytest

URL = "/accounts/api/v1/profile/"


@pytest.mark.django_db
class TestProfile:
    def test_returns_own_profile(self, auth_client, user):
        user.profile.first_name = "Ali"
        user.profile.last_name = "Rezaei"
        user.profile.save()
        response = auth_client(user).get(URL)
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == user.email
        assert data["first_name"] == "Ali"
        assert data["user"] == user.pk

    def test_does_not_return_other_users_profile(self, auth_client, user, other_user):
        response = auth_client(user).get(URL)
        assert response.json()["email"] == user.email
        assert response.json()["email"] != other_user.email

    def test_anonymous_rejected(self, api_client):
        assert api_client.get(URL).status_code in (401, 403)

    def test_unverified_user_forbidden(self, auth_client, unverified_user):
        assert auth_client(unverified_user).get(URL).status_code == 403

    @pytest.mark.parametrize("method", ["put", "patch", "delete", "post"])
    def test_read_only_endpoint(self, auth_client, user, method):
        response = getattr(auth_client(user), method)(URL, {}, format="json")
        assert response.status_code == 405
