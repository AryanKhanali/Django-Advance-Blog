from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from blog.models import Post

LIST_URL = reverse("blog:api-v1:post-list")


def detail_url(pk):
    return reverse("blog:api-v1:post-detail", kwargs={"pk": pk})


@pytest.mark.django_db
class TestPostList:
    def test_anonymous_can_list(self, api_client, staff_user, make_post):
        make_post(staff_user)
        response = api_client.get(LIST_URL)
        assert response.status_code == 200

    def test_pagination_structure(self, api_client, staff_user, make_post):
        for i in range(3):
            make_post(staff_user, title=f"post {i}")
        data = api_client.get(LIST_URL).json()
        assert {
            "count",
            "total_pages",
            "current_page",
            "page_size",
            "next",
            "previous",
            "results",
        } <= data.keys()
        assert data["count"] == 3
        assert data["page_size"] == 2
        assert data["total_pages"] == 2
        assert len(data["results"]) == 2
        assert data["next"] is not None

    def test_second_page(self, api_client, staff_user, make_post):
        for i in range(3):
            make_post(staff_user, title=f"post {i}")
        data = api_client.get(LIST_URL, {"page": 2}).json()
        assert len(data["results"]) == 1
        assert data["previous"] is not None

    def test_list_item_representation(
        self, api_client, staff_user, make_post, category
    ):
        make_post(staff_user)
        item = api_client.get(LIST_URL).json()["results"][0]
        assert item["state"] == "list"
        assert "content" not in item
        assert item["snippet"] == "x" * 300
        assert item["category"] == category.name

    def test_unpublished_hidden_from_anonymous(self, api_client, staff_user, make_post):
        make_post(staff_user, title="draft", status=False)
        make_post(staff_user, title="live", status=True)
        titles = [p["title"] for p in api_client.get(LIST_URL).json()["results"]]
        assert titles == ["live"]

    def test_future_published_date_hidden(self, api_client, staff_user, make_post):
        make_post(
            staff_user,
            title="future",
            published_date=timezone.now() + timedelta(days=1),
        )
        assert api_client.get(LIST_URL).json()["count"] == 0

    def test_staff_sees_all(self, auth_client, staff_user, make_post):
        make_post(staff_user, status=False)
        make_post(
            staff_user,
            published_date=timezone.now() + timedelta(days=1),
        )
        make_post(staff_user)
        response = auth_client(staff_user).get(LIST_URL)
        assert response.json()["count"] == 3

    def test_default_ordering_newest_first(self, api_client, staff_user, make_post):
        now = timezone.now()
        make_post(staff_user, title="old", published_date=now - timedelta(days=2))
        make_post(staff_user, title="new", published_date=now - timedelta(days=1))
        titles = [p["title"] for p in api_client.get(LIST_URL).json()["results"]]
        assert titles == ["new", "old"]

    def test_ordering_param(self, api_client, staff_user, make_post):
        now = timezone.now()
        make_post(staff_user, title="old", published_date=now - timedelta(days=2))
        make_post(staff_user, title="new", published_date=now - timedelta(days=1))
        response = api_client.get(LIST_URL, {"ordering": "published_date"})
        titles = [p["title"] for p in response.json()["results"]]
        assert titles == ["old", "new"]

    def test_search_by_title(self, api_client, staff_user, make_post):
        make_post(staff_user, title="django testing")
        make_post(staff_user, title="something else")
        response = api_client.get(LIST_URL, {"search": "django"})
        assert response.json()["count"] == 1

    def test_filter_by_category(self, api_client, staff_user, make_post, category):
        from blog.models import Category

        other = Category.objects.create(name="Sport")
        make_post(staff_user, category=category)
        make_post(staff_user, category=other)
        response = api_client.get(LIST_URL, {"category": other.pk})
        results = response.json()["results"]
        assert len(results) == 1
        assert results[0]["category"] == "Sport"

    def test_post_without_category(self, api_client, staff_user, make_post):
        make_post(staff_user, category=None)
        response = api_client.get(LIST_URL)
        assert response.status_code == 200


@pytest.mark.django_db
class TestPostRetrieve:
    def test_anonymous_can_retrieve(self, api_client, staff_user, make_post):
        post = make_post(staff_user)
        response = api_client.get(detail_url(post.pk))
        assert response.status_code == 200

    def test_single_representation(self, api_client, staff_user, make_post):
        post = make_post(staff_user)
        data = api_client.get(detail_url(post.pk)).json()
        assert data["state"] == "single"
        assert data["content"] == post.content
        assert "snippet" not in data
        assert "post_list" in data

    def test_unpublished_is_404_for_anonymous(self, api_client, staff_user, make_post):
        post = make_post(staff_user, status=False)
        assert api_client.get(detail_url(post.pk)).status_code == 404

    def test_unpublished_visible_to_staff(self, auth_client, staff_user, make_post):
        post = make_post(staff_user, status=False)
        response = auth_client(staff_user).get(detail_url(post.pk))
        assert response.status_code == 200

    def test_nonexistent_is_404(self, api_client):
        assert api_client.get(detail_url(9999)).status_code == 404


@pytest.mark.django_db
class TestPostCreate:
    payload = {"title": "New post", "content": "body", "status": True}

    def test_anonymous_rejected(self, api_client):
        response = api_client.post(LIST_URL, self.payload, format="json")
        assert response.status_code in (401, 403)
        assert Post.objects.count() == 0

    def test_non_staff_forbidden(self, auth_client, user):
        response = auth_client(user).post(LIST_URL, self.payload, format="json")
        assert response.status_code == 403
        assert Post.objects.count() == 0

    def test_staff_can_create(self, auth_client, staff_user, category):
        payload = {**self.payload, "category": category.pk}
        response = auth_client(staff_user).post(LIST_URL, payload, format="json")
        assert response.status_code == 201
        post = Post.objects.get()
        assert post.title == "New post"
        assert post.category == category

    def test_author_is_set_from_request_user(
        self, auth_client, staff_user, other_staff
    ):
        payload = {**self.payload, "author": other_staff.profile.pk}
        auth_client(staff_user).post(LIST_URL, payload, format="json")
        assert Post.objects.get().author == staff_user.profile

    @pytest.mark.parametrize("missing", ["title", "content"])
    def test_required_fields(self, auth_client, staff_user, missing):
        payload = {k: v for k, v in self.payload.items() if k != missing}
        response = auth_client(staff_user).post(LIST_URL, payload, format="json")
        assert response.status_code == 400
        assert missing in response.json()

    def test_title_max_length(self, auth_client, staff_user):
        payload = {**self.payload, "title": "a" * 256}
        response = auth_client(staff_user).post(LIST_URL, payload, format="json")
        assert response.status_code == 400

    def test_invalid_category(self, auth_client, staff_user):
        payload = {**self.payload, "category": 9999}
        response = auth_client(staff_user).post(LIST_URL, payload, format="json")
        assert response.status_code == 400


@pytest.mark.django_db
class TestPostUpdateDelete:
    def test_owner_can_update(self, auth_client, staff_user, make_post):
        post = make_post(staff_user)
        response = auth_client(staff_user).patch(
            detail_url(post.pk), {"title": "Changed"}, format="json"
        )
        assert response.status_code == 200
        post.refresh_from_db()
        assert post.title == "Changed"

    def test_full_update_with_put(self, auth_client, staff_user, make_post):
        post = make_post(staff_user)
        payload = {"title": "Put title", "content": "put body", "status": True}
        response = auth_client(staff_user).put(
            detail_url(post.pk), payload, format="json"
        )
        assert response.status_code == 200
        post.refresh_from_db()
        assert post.content == "put body"

    def test_other_staff_cannot_update(
        self, auth_client, staff_user, other_staff, make_post
    ):
        post = make_post(staff_user)
        response = auth_client(other_staff).patch(
            detail_url(post.pk), {"title": "Hacked"}, format="json"
        )
        assert response.status_code == 403
        post.refresh_from_db()
        assert post.title != "Hacked"

    def test_non_staff_cannot_update(self, auth_client, user, staff_user, make_post):
        post = make_post(staff_user)
        response = auth_client(user).patch(
            detail_url(post.pk), {"title": "Hacked"}, format="json"
        )
        assert response.status_code == 403

    def test_anonymous_cannot_update(self, api_client, staff_user, make_post):
        post = make_post(staff_user)
        response = api_client.patch(detail_url(post.pk), {"title": "x"}, format="json")
        assert response.status_code in (401, 403)

    def test_author_cannot_be_changed(
        self, auth_client, staff_user, other_staff, make_post
    ):
        post = make_post(staff_user)
        auth_client(staff_user).patch(
            detail_url(post.pk), {"author": other_staff.profile.pk}, format="json"
        )
        post.refresh_from_db()
        assert post.author == staff_user.profile

    def test_owner_can_delete(self, auth_client, staff_user, make_post):
        post = make_post(staff_user)
        response = auth_client(staff_user).delete(detail_url(post.pk))
        assert response.status_code == 204
        assert not Post.objects.filter(pk=post.pk).exists()

    def test_other_staff_cannot_delete(
        self, auth_client, staff_user, other_staff, make_post
    ):
        post = make_post(staff_user)
        response = auth_client(other_staff).delete(detail_url(post.pk))
        assert response.status_code == 403
        assert Post.objects.filter(pk=post.pk).exists()

    def test_anonymous_cannot_delete(self, api_client, staff_user, make_post):
        post = make_post(staff_user)
        response = api_client.delete(detail_url(post.pk))
        assert response.status_code in (401, 403)
        assert Post.objects.filter(pk=post.pk).exists()
