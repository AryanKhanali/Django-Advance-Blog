import pytest

from accounts.models import Profile, User

URL = "/accounts/api/v1/registeration/"
STRONG = "Str0ng!Pass#2026"


@pytest.mark.django_db
class TestRegistration:
    payload = {"email": "new@test.com", "password": STRONG, "password1": STRONG}

    def test_valid_registration(self, api_client, mock_email_thread):
        response = api_client.post(URL, self.payload, format="json")
        assert response.status_code == 201
        assert response.json() == {"email": "new@test.com"}

    def test_user_created_inactive_and_unverified(self, api_client, mock_email_thread):
        api_client.post(URL, self.payload, format="json")
        user = User.objects.get(email="new@test.com")
        assert user.is_verified is False
        assert user.check_password(STRONG)

    def test_profile_created_by_signal(self, api_client, mock_email_thread):
        api_client.post(URL, self.payload, format="json")
        assert Profile.objects.filter(user__email="new@test.com").exists()

    def test_activation_email_is_sent(self, api_client, mock_email_thread):
        api_client.post(URL, self.payload, format="json")
        mock_email_thread.assert_called_once()
        mock_email_thread.return_value.start.assert_called_once()

    def test_password_is_not_returned(self, api_client, mock_email_thread):
        response = api_client.post(URL, self.payload, format="json")
        assert "password" not in response.json()

    def test_password_mismatch(self, api_client, mock_email_thread):
        payload = {**self.payload, "password1": "Different!Pass#1"}
        response = api_client.post(URL, payload, format="json")
        assert response.status_code == 400
        assert User.objects.count() == 0
        mock_email_thread.assert_not_called()

    def test_weak_password(self, api_client, mock_email_thread):
        payload = {**self.payload, "password": "123", "password1": "123"}
        response = api_client.post(URL, payload, format="json")
        assert response.status_code == 400
        assert "password" in response.json()
        assert User.objects.count() == 0

    def test_duplicate_email(self, api_client, user, mock_email_thread):
        payload = {**self.payload, "email": user.email}
        response = api_client.post(URL, payload, format="json")
        assert response.status_code == 400
        assert "email" in response.json()
        assert User.objects.count() == 1

    def test_invalid_email(self, api_client, mock_email_thread):
        payload = {**self.payload, "email": "not-an-email"}
        response = api_client.post(URL, payload, format="json")
        assert response.status_code == 400

    @pytest.mark.parametrize("missing", ["email", "password", "password1"])
    def test_required_fields(self, api_client, mock_email_thread, missing):
        payload = {k: v for k, v in self.payload.items() if k != missing}
        response = api_client.post(URL, payload, format="json")
        assert response.status_code == 400
        assert User.objects.count() == 0
