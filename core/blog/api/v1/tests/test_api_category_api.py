import pytest
from django.urls import reverse

from blog.models import Category

LIST_URL = reverse("blog:api-v1:category-list")


def detail_url(pk):
    return reverse("blog:api-v1:category-detail", kwargs={"pk": pk})


@pytest.mark.django_db
class TestCategoryAPI:
    def test_anonymous_can_list(self, api_client, category):
        response = api_client.get(LIST_URL)
        assert response.status_code == 200
        assert response.json()[0]["name"] == category.name

    def test_anonymous_can_retrieve(self, api_client, category):
        response = api_client.get(detail_url(category.pk))
        assert response.status_code == 200
        assert response.json() == {"id": category.pk, "name": category.name}

    def test_anonymous_cannot_create(self, api_client):
        response = api_client.post(LIST_URL, {"name": "New"}, format="json")
        assert response.status_code in (401, 403)

    def test_authenticated_can_create(self, auth_client, user):
        response = auth_client(user).post(LIST_URL, {"name": "New"}, format="json")
        assert response.status_code == 201
        assert Category.objects.filter(name="New").exists()

    def test_name_required(self, auth_client, user):
        response = auth_client(user).post(LIST_URL, {}, format="json")
        assert response.status_code == 400
        assert "name" in response.json()

    def test_authenticated_can_update(self, auth_client, user, category):
        response = auth_client(user).patch(
            detail_url(category.pk), {"name": "Renamed"}, format="json"
        )
        assert response.status_code == 200
        category.refresh_from_db()
        assert category.name == "Renamed"

    def test_anonymous_cannot_update(self, api_client, category):
        response = api_client.patch(
            detail_url(category.pk), {"name": "x"}, format="json"
        )
        assert response.status_code in (401, 403)

    def test_authenticated_can_delete(self, auth_client, user, category):
        response = auth_client(user).delete(detail_url(category.pk))
        assert response.status_code == 204

    def test_deleting_category_keeps_posts(
        self, auth_client, user, staff_user, category, make_post
    ):
        post = make_post(staff_user)
        auth_client(user).delete(detail_url(category.pk))
        post.refresh_from_db()
        assert post.category is None
