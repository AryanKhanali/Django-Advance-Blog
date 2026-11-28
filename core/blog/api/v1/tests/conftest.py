import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from ....models import Category
from ....models import Post
from accounts.models import Profile

User = get_user_model()


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def make_user(db):
    def _make(email, is_staff=False, password="Test@12345"):
        user = User.objects.create_user(email=email, password=password)
        user.is_staff = is_staff
        user.save()
        Profile.objects.get_or_create(user=user)
        return user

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
def auth_client(api_client):
    def _auth(user):
        client = APIClient()
        client.force_authenticate(user=user)
        return client

    return _auth


@pytest.fixture
def category(db):

    return Category.objects.create(name="Tech")


@pytest.fixture
def make_post(db, category):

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
