from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver

from .users import User


class Profile(models.Model):
    """
    the profile was connected to User model
    """

    user = models.OneToOneField("User", on_delete=models.CASCADE)
    first_name = models.CharField(max_length=255)
    last_name = models.CharField(max_length=255)
    image = models.ImageField(null=True, blank=True)
    discription = models.TextField(null=True)
    created_date = models.DateTimeField(auto_now_add=True)
    updated_date = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.user.email


# the signal for make profile automatic when user aded


@receiver(post_save, sender=User)
def save_profie(sender, instance, created, **kwargs):
    if created:
        Profile.objects.create(user=instance)
