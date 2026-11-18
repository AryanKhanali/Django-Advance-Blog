from django.test import TestCase,Client
from django.urls import reverse
from ..models import Post
from django.contrib.auth import get_user_model
class TestBlogView(TestCase):
    def setUp(self):
        self.client=Client()
        self.user=get_user_model().objects.create_user(
        email="test@test.com", password="test"
                )
        self.profile=self.user.profile
        self.post=Post.objects.create(
            author=self.profile,
            title="test",
            content="test",
            status=True
                )
        #active test user
        self.user.is_verified = True
        self.user.is_active=True
        self.user.save()

    def test_blog_index_url(self):
        url=reverse("blog:index")
        response=self.client.get(url)
        self.assertEqual(response.status_code,200)
        self.assertTemplateUsed(template_name="blog/blog_index.html")
        self.assertTrue(str(response.content).find("hello world"))

    def test_blog_post_list_response(self):
        url=reverse("blog:posts")
        response=self.client.get(url)
        self.assertEqual(response.status_code,200)


    def test_blog_post_create_response(self):
            url=reverse("blog:create_post")
            response=self.client.get(url)
            self.assertEqual(response.status_code,200)

    def test_blog_post_detail_logined_response(self):
        self.client.force_login(self.user)
        url=reverse("blog:post_detail",kwargs={"pk":self.post.id})
        response=self.client.get(url)
        self.assertEqual(response.status_code,200)

    def test_blog_post_detail_anonymous_response(self):
        url=reverse("blog:post_detail",kwargs={"pk":self.post.id})
        response=self.client.get(url)
        self.assertEqual(response.status_code,302)