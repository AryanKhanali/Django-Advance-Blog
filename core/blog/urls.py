from django.urls import include, path

from . import views

app_name = "blog"
urlpatterns = [
    path("", views.IndexView.as_view(), name="index"),
    path("posts/", views.PostListView.as_view(), name="posts"),
    path("post/<int:pk>", views.PostDetailView.as_view(), name="post_detail"),
    path("post/create/", views.CreatePostView.as_view(), name="create_post"),
    path("api/v1/", include("blog.api.v1.urls")),
]
