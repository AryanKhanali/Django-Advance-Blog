from unittest.mock import MagicMock

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

User = get_user_model()
PASSWORD = "Test@12345"


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def make_user(db):
    def _make(
        email, is_staff=False, password=PASSWORD, is_active=True, is_verified=True
    ):
        return User.objects.create_user(
            email=email,
            password=password,
            is_staff=is_staff,
            is_active=is_active,
            is_verified=is_verified,
        )

    return _make


@pytest.fixture
def user(make_user):
    return make_user("user@test.com")


@pytest.fixture
def other_user(make_user):
    return make_user("other@test.com")


@pytest.fixture
def staff_user(make_user):
    return make_user("staff@test.com", is_staff=True)


@pytest.fixture
def other_staff(make_user):
    return make_user("staff2@test.com", is_staff=True)


@pytest.fixture
def unverified_user(make_user):
    return make_user("unverified@test.com", is_verified=False)


@pytest.fixture
def registered_like_user(make_user):
    """دقیقاً شبیه کاربری که تازه ثبت‌نام کرده: غیرفعال و تأییدنشده"""
    return make_user("new@test.com", is_active=False, is_verified=False)


@pytest.fixture
def auth_client():
    def _auth(user):
        client = APIClient()
        client.force_authenticate(user=user)
        return client

    return _auth


@pytest.fixture
def mock_email_thread(monkeypatch):
    mock = MagicMock()
    monkeypatch.setattr("accounts.api.v1.views.EmailThread", mock)
    return mock


@pytest.fixture
def category(db):
    from blog.models import Category

    return Category.objects.create(name="Tech")


@pytest.fixture
def make_post(db, category):
    from blog.models import Post

    def _make(author_user, **kwargs):
        data = {
            "author": author_user.profile,
            "title": "Sample title",
            "content": "x" * 400,
            "status": True,
            "category": category,
        }
        data.update(kwargs)
        return Post.objects.create(**data)

    return _make
