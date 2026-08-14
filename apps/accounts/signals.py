import logging
from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import EmailVerificationToken, User
from .services import send_verification_email

logger = logging.getLogger(__name__)


@receiver(post_save, sender=User)
def create_email_token_on_user_create(sender, instance, created, **kwargs):
    if created and not instance.is_active:
        token = EmailVerificationToken.objects.create(user=instance)
        try:
            # Pass the token instance directly
            send_verification_email(user=instance, token=token)
        except Exception as e:
            logger.error(
                f'Error sending verification email for user {instance.email}: {e}'
            )