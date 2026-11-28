import django_filters

from ...models import Category, Post


class PostFilter(django_filters.FilterSet):
    category = django_filters.ModelMultipleChoiceFilter(
        queryset=Category.objects.all(),
    )

    class Meta:
        model = Post
        fields = ["category", "author", "status"]
