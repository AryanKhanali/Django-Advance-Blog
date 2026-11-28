from django.core.management.base import BaseCommand
from faker import Faker
from accounts.models import Profile, User
from blog.models import Category, Post
from django.utils import timezone
import random

category_list = ["It", "Design", "Fun"]


class Command(BaseCommand):
    def __init__(self):
        super().__init__()
        self.fake = Faker()

    help = "insert dummy data to db"

    def handle(self, *args, **options):
        user = User.objects.create_user(email=self.fake.email(), password="Test@1234")
        profile = Profile.objects.get(user=user)
        profile.first_name = self.fake.first_name()
        profile.last_name = self.fake.last_name()
        profile.description = self.fake.paragraph(nb_sentences=5)
        profile.save()
        for name in category_list:
            Category.objects.get_or_create(name=name)
        for _ in range(10):
            Post.objects.create(
                author=profile,
                title=self.fake.paragraph(nb_sentences=1),
                content=self.fake.paragraph(nb_sentences=15),
                status=random.choice([True, False]),
                published_date=timezone.now(),
                category=Category.objects.get(name=random.choice(category_list)),
            )
