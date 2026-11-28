from django.test import TestCase
from ..models import Category, Post
from ..froms import PostCreateForm
from django.utils import timezone
from django.contrib.auth import get_user_model


class TestPostForm(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_user(
            email="test@test.com", password="test"
        )
        self.profile = user.profile

    def test_post_form_with_valid_data(self):
        category_obj = Category.objects.create(name="test")
        form = PostCreateForm(
            data={
                "author": self.profile,
                "title": "test",
                "content": "test",
                "status": True,
                "category": category_obj,
                "pubished_date": timezone.now(),
            }
        )
        self.assertTrue(form.is_valid())

    def test_form_with_empty_data(self):
        form = PostCreateForm(data={})
        self.assertFalse(form.is_valid())

    def test_form_with_no_validate_data(self):
        form = PostCreateForm(
            data={
                "author": "test",
                "title": "test",
                "content": "test",
                "status": True,
                "category": "",
                "pubished_date": timezone.now(),
            }
        )
        self.assertFalse(form.is_valid())
