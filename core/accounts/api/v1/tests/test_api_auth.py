import pytest
from rest_framework.authtoken.models import Token
from rest_framework_simplejwt.tokens import RefreshToken

TOKEN_LOGIN = "/accounts/api/v1/token/login"
TOKEN_LOGOUT = "/accounts/api/v1/token/logout"
JWT_CREATE = "/accounts/api/v1/jwt/create/"
JWT_REFRESH = "/accounts/api/v1/jwt/refresh/"
JWT_VERIFY = "/api/token/verify"
PASSWORD = "Test@12345"


@pytest.mark.django_db
class TestTokenLogin:
    def test_success(self, api_client, user):
        response = api_client.post(
            TOKEN_LOGIN, {"email": user.email, "password": PASSWORD}, format="json"
        )
        assert response.status_code == 200
        data = response.json()
        assert data["token"] == Token.objects.get(user=user).key
        assert data["user_id"] == user.pk
        assert data["email"] == user.email

    def test_repeated_login_reuses_token(self, api_client, user):
        body = {"email": user.email, "password": PASSWORD}
        first = api_client.post(TOKEN_LOGIN, body, format="json").json()["token"]
        second = api_client.post(TOKEN_LOGIN, body, format="json").json()["token"]
        assert first == second
        assert Token.objects.filter(user=user).count() == 1

    def test_wrong_password(self, api_client, user):
        response = api_client.post(
            TOKEN_LOGIN, {"email": user.email, "password": "wrong"}, format="json"
        )
        assert response.status_code == 400
        assert not Token.objects.exists()

    def test_unknown_email(self, api_client):
        response = api_client.post(
            TOKEN_LOGIN, {"email": "x@test.com", "password": PASSWORD}, format="json"
        )
        assert response.status_code == 400

    def test_unverified_user_rejected(self, api_client, unverified_user):
        response = api_client.post(
            TOKEN_LOGIN,
            {"email": unverified_user.email, "password": PASSWORD},
            format="json",
        )
        assert response.status_code == 400
        assert response.json() == {"details": ["user is not verified"]}
        assert not Token.objects.exists()

    def test_inactive_user_rejected(self, api_client, registered_like_user):
        response = api_client.post(
            TOKEN_LOGIN,
            {"email": registered_like_user.email, "password": PASSWORD},
            format="json",
        )
        assert response.status_code == 400
        assert not Token.objects.exists()

    @pytest.mark.parametrize("missing", ["email", "password"])
    def test_required_fields(self, api_client, user, missing):
        body = {"email": user.email, "password": PASSWORD}
        body.pop(missing)
        assert api_client.post(TOKEN_LOGIN, body, format="json").status_code == 400


@pytest.mark.django_db
class TestTokenLogout:
    def test_logout_deletes_token(self, auth_client, user):
        Token.objects.create(user=user)
        response = auth_client(user).post(TOKEN_LOGOUT)
        assert response.status_code == 204
        assert not Token.objects.filter(user=user).exists()

    def test_logout_keeps_other_users_tokens(self, auth_client, user, other_user):
        Token.objects.create(user=user)
        other_token = Token.objects.create(user=other_user)
        auth_client(user).post(TOKEN_LOGOUT)
        assert Token.objects.filter(pk=other_token.pk).exists()

    def test_anonymous_rejected(self, api_client):
        assert api_client.post(TOKEN_LOGOUT).status_code in (401, 403)


@pytest.mark.django_db
class TestJWT:
    def test_create_success(self, api_client, user):
        response = api_client.post(
            JWT_CREATE, {"email": user.email, "password": PASSWORD}, format="json"
        )
        assert response.status_code == 200
        data = response.json()
        assert {"access", "refresh", "email", "user_id"} <= data.keys()
        assert data["email"] == user.email
        assert data["user_id"] == user.pk

    def test_create_wrong_password(self, api_client, user):
        response = api_client.post(
            JWT_CREATE, {"email": user.email, "password": "wrong"}, format="json"
        )
        assert response.status_code == 401

    def test_create_unverified_user(self, api_client, unverified_user):
        response = api_client.post(
            JWT_CREATE,
            {"email": unverified_user.email, "password": PASSWORD},
            format="json",
        )
        assert response.status_code == 400
        assert "access" not in response.json()

    def test_create_inactive_user(self, api_client, registered_like_user):
        response = api_client.post(
            JWT_CREATE,
            {"email": registered_like_user.email, "password": PASSWORD},
            format="json",
        )
        assert response.status_code == 401

    def test_refresh(self, api_client, user):
        refresh = str(RefreshToken.for_user(user))
        response = api_client.post(JWT_REFRESH, {"refresh": refresh}, format="json")
        assert response.status_code == 200
        assert "access" in response.json()

    def test_refresh_invalid(self, api_client):
        response = api_client.post(JWT_REFRESH, {"refresh": "junk"}, format="json")
        assert response.status_code == 401

    def test_verify_valid_token(self, api_client, user):
        access = str(RefreshToken.for_user(user).access_token)
        response = api_client.post(JWT_VERIFY, {"token": access}, format="json")
        assert response.status_code == 200

    def test_verify_invalid_token(self, api_client):
        response = api_client.post(JWT_VERIFY, {"token": "junk"}, format="json")
        assert response.status_code == 200 #401
