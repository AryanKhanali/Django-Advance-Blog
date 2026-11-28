from django.contrib import admin

from .models import Category, Post


# Register your models here.
@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ["title", "author", "status", "published_date"]
    list_editable = ["status"]


admin.site.register(Category)
