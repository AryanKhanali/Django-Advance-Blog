from django.test import TestCase
from django.contrib.auth import get_user_model
from ..models import Post
class TestPostModel(TestCase):
    def setUp(self):
        """
        make user,post,profile,category for test
        """
        self.user=get_user_model().objects.create_user(
        email="test@test.com", password="test"
        )
        self.profile=self.user.profile
        
        
    def test_create_post_with_validate_data(self):
        post=Post.objects.create(
            author=self.profile,
            title="test",
            content="test",
            status=True
        )
        self.assertEqual(post.title,"test")
