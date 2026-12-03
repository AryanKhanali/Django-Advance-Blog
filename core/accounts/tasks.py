from celery import shared_task
from django.core.mail import EmailMessage
from django.template.loader import render_to_string
from django.conf import settings
from django.urls import reverse
from django.utils import timezone
from datetime import timedelta
from django.contrib.auth import get_user_model

@shared_task(
    bind=True,
    max_retries=3,
    default_retry_delay=30,
)
def send_email_task(self, token, name, user_email):

    try:
        html_content = render_to_string(
            "email/activation.html",
            {
                "token": token,
                "name": name,
                "url":f"{settings.SITE_URL}{reverse("accounts:api-v1:activation",kwargs={"token":token})}"
            }
        )

        email = EmailMessage(
            subject="Account Activation",
            body=html_content,
            from_email="noreply@example.com",
            to=[user_email],
        )

        email.content_subtype = "html"
        email.send(fail_silently=False)

    except Exception as exc:
        raise self.retry(exc=exc)

@shared_task()
def delete_not_active_user_after_3_days():
    User=get_user_model()
    expiration_date = timezone.now() - timedelta(days=3)
    deleted_count, deleted_details = User.objects.filter(
    is_active=False,
    created_date__lte=expiration_date
    ).delete()

    return {
        "deleted_count": deleted_count,
        "details": deleted_details
    }


