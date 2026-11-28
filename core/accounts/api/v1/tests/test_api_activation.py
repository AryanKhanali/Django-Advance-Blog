from datetime import timedelta

import jwt
import pytest
from decouple import config
from django.utils import timezone
from rest_framework_simplejwt.tokens import RefreshToken

CONFIRM = "/accounts/api/v1/activation/confirm/{token}"
RESEND = "/accounts/api/v1/activation/resend/"
LOGIN = "/accounts/api/v1/token/login"


def make_token(user):
    return str(RefreshToken.for_user(user).access_token)


@pytest.mark.django_db
class TestActivationConfirm:
    def test_valid_token_verifies_user(self, api_client, registered_like_user):
        token = make_token(registered_like_user)
        response = api_client.get(CONFIRM.format(token=token))
        assert response.status_code == 200
        registered_like_user.refresh_from_db()
        assert registered_like_user.is_verified is True

    def test_activated_user_can_login(self, api_client, registered_like_user):
        """باگ: بعد از activation، کاربر باید بتونه لاگین کنه"""
        from accounts.models import User

        User.objects.filter(pk=registered_like_user.pk).update()
        api_client.get(CONFIRM.format(token=make_token(registered_like_user)))
        response = api_client.post(
            LOGIN,
            {"email": registered_like_user.email, "password": "Test@12345"},
            format="json",
        )
        assert response.status_code == 200

    def test_already_verified_user(self, api_client, user):
        response = api_client.get(CONFIRM.format(token=make_token(user)))
        assert response.status_code == 200
        assert "already" in response.json()["details"]

    def test_invalid_token(self, api_client):
        response = api_client.get(CONFIRM.format(token="garbage.token.value"))
        assert response.status_code == 400
        assert response.json() == {"details": "token is not valid"}

    def test_expired_token(self, api_client, registered_like_user):
        token = jwt.encode(
            {
                "user_id": registered_like_user.id,
                "exp": timezone.now() - timedelta(minutes=1),
            },
            config("SECRET_KEY"),
            algorithm="HS256",
        )
        response = api_client.get(CONFIRM.format(token=token))
        assert response.status_code == 400
        registered_like_user.refresh_from_db()
        assert registered_like_user.is_verified is False

    def test_token_signed_with_wrong_key(self, api_client, registered_like_user):
        token = jwt.encode(
            {"user_id": registered_like_user.id}, "wrong-key", algorithm="HS256"
        )
        response = api_client.get(CONFIRM.format(token=token))
        assert response.status_code == 400
        registered_like_user.refresh_from_db()
        assert registered_like_user.is_verified is False

    def test_token_for_nonexistent_user(self, api_client):
        token = jwt.encode({"user_id": 9999}, config("SECRET_KEY"), algorithm="HS256")
        assert api_client.get(CONFIRM.format(token=token)).status_code == 404


@pytest.mark.django_db
class TestActivationResend:
    def test_resend_for_unverified_user(
        self, api_client, unverified_user, mock_email_thread
    ):
        response = api_client.post(
            RESEND, {"email": unverified_user.email}, format="json"
        )
        assert response.status_code == 200
        mock_email_thread.return_value.start.assert_called_once()

    def test_verified_user_rejected(self, api_client, user, mock_email_thread):
        response = api_client.post(RESEND, {"email": user.email}, format="json")
        assert response.status_code == 400
        mock_email_thread.assert_not_called()

    def test_unknown_email_rejected(self, api_client, mock_email_thread):
        response = api_client.post(RESEND, {"email": "nobody@test.com"}, format="json")
        assert response.status_code == 400
        mock_email_thread.assert_not_called()

    def test_invalid_email_format(self, api_client, mock_email_thread):
        response = api_client.post(RESEND, {"email": "bad"}, format="json")
        assert response.status_code == 400

    def test_email_required(self, api_client, mock_email_thread):
        assert api_client.post(RESEND, {}, format="json").status_code == 400
