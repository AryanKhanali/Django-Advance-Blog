from django.test import TestCase,SimpleTestCase
from django.urls import reverse,resolve
from ..views import IndexView,PostDetailView,PostListView,CreatePostView
from accounts.models import Profile
from ..models import Post
from django.contrib.auth import get_user_model
class TestUrl(TestCase):
    """
    func for test blog urls
    """
    def setUp(self):
        user=get_user_model().objects.create_user(
            email="test@test.com", password="test"
        )
        profile=user.profile
        self.post=Post.objects.create(
            author=profile,
            title="test",
            content="test",
            status=True
        )
        
    def test_blog_index_url_resolve(self):
        #for index view
        url=reverse("blog:index")
        self.assertEqual(resolve(url).func.view_class,IndexView)

    def test_blog_post_list_url_resolve(self):
        #for post list view
        url=reverse("blog:posts")
        self.assertEqual(resolve(url).func.view_class,PostListView)

    def test_blog_detail_url_resolve(self):
        #for post detail view
        url=reverse("blog:post_detail",kwargs={"pk":self.post.id})
        self.assertEqual(resolve(url).func.view_class,PostDetailView)

    def test_blog_post_create_resolve(self):
        #for create post view
        url=reverse("blog:create_post")
        self.assertEqual(resolve(url).func.view_class,CreatePostView)




