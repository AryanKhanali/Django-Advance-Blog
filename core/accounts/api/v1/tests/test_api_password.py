import pytest
from rest_framework.authtoken.models import Token

URL = "/accounts/api/v1/change-password/"
OLD = "Test@12345"
NEW = "N3w!Strong#Pass"


def body(**overrides):
    data = {"old_password": OLD, "new_password": NEW, "new_password1": NEW}
    data.update(overrides)
    return data


@pytest.mark.django_db
class TestChangePassword:
    def test_success(self, auth_client, user):
        response = auth_client(user).put(URL, body(), format="json")
        assert response.status_code == 200
        user.refresh_from_db()
        assert user.check_password(NEW)
        assert not user.check_password(OLD)

    def test_tokens_are_deleted(self, auth_client, user):
        Token.objects.create(user=user)
        auth_client(user).put(URL, body(), format="json")
        assert not Token.objects.filter(user=user).exists()

    def test_wrong_old_password(self, auth_client, user):
        response = auth_client(user).put(URL, body(old_password="wrong"), format="json")
        assert response.status_code == 400
        assert "old_password" in response.json()
        user.refresh_from_db()
        assert user.check_password(OLD)

    def test_new_passwords_mismatch(self, auth_client, user):
        response = auth_client(user).put(
            URL, body(new_password1="Other!Pass#999"), format="json"
        )
        assert response.status_code == 400
        user.refresh_from_db()
        assert user.check_password(OLD)

    def test_weak_new_password(self, auth_client, user):
        response = auth_client(user).put(
            URL, body(new_password="123", new_password1="123"), format="json"
        )
        assert response.status_code == 400
        assert "password" in response.json()

    @pytest.mark.parametrize(
        "missing", ["old_password", "new_password", "new_password1"]
    )
    def test_required_fields(self, auth_client, user, missing):
        data = body()
        data.pop(missing)
        assert auth_client(user).put(URL, data, format="json").status_code == 400

    def test_anonymous_rejected(self, api_client):
        assert api_client.put(URL, body(), format="json").status_code in (401, 403)

    def test_unverified_user_forbidden(self, auth_client, unverified_user):
        response = auth_client(unverified_user).put(URL, body(), format="json")
        assert response.status_code == 403

    @pytest.mark.parametrize("method", ["get", "post", "patch", "delete"])
    def test_other_methods_not_allowed(self, auth_client, user, method):
        response = getattr(auth_client(user), method)(URL)
        assert response.status_code == 405

    def test_only_changes_own_password(self, auth_client, user, other_user):
        auth_client(user).put(URL, body(), format="json")
        other_user.refresh_from_db()
        assert other_user.check_password(OLD)
