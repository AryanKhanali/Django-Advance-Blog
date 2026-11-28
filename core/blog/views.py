from django.urls import reverse_lazy
from django.utils import timezone
from django.views.generic import CreateView, DetailView, ListView, TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin
from .froms import PostCreateForm
from .models import Post

# Create your views here.


class IndexView(TemplateView):
    template_name = "blog/blog_index.html"


class PostListView(ListView):
    model = Post
    context_object_name = "posts"

    def get_queryset(self):
        posts = (
            super()
            .get_queryset()
            .filter(status=True, pubished_date__lte=timezone.now())
            .order_by("-pubished_date")
        )
        return posts


class PostDetailView(LoginRequiredMixin, DetailView):
    model = Post
    context_object_name = "post"


class CreatePostView(CreateView):
    model = Post
    form_class = PostCreateForm
    success_url = reverse_lazy("blog:posts")

    def form_valid(self, form):
        form.instance.author = self.request.user
        form.save()
        return super().form_valid(form)
