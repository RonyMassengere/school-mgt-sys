import logging
import threading
from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string

logger = logging.getLogger(__name__)


def _send_verification_email_worker(user, token):
    try:
        token_str = str(token.id) if hasattr(token, 'id') else str(token)

        user_name = (
            user.get_full_name().strip()
            if hasattr(user, 'get_full_name') and user.get_full_name().strip()
            else getattr(user, 'first_name', user.username)
        )

        # 3. Build absolute URL
        domain = getattr(settings, 'SITE_URL', 'http://127.0.0.1:8000')
        verify_url = f'{domain}/api/v1/accounts/verify-email/?token={token_str}'

        # 4. Context for template rendering
        context = {
            'user': user,
            'user_name': user_name,
            'verify_url': verify_url,
        }

        # 5. Render HTML and plain text bodies
        html_body = render_to_string('accounts/verify_email.html', context)
        plain_message = f'Hello {user_name},\n\nPlease verify your email by clicking: {verify_url}'

        # 6. Send email
        send_mail(
            subject=f'Welcome {user_name}! Verify Your Account',
            message=plain_message,
            from_email=getattr(
                settings, 'DEFAULT_FROM_EMAIL', 'noreply@schoolsystem.com'
            ),
            recipient_list=[user.email],
            html_message=html_body,
            fail_silently=False,
        )
        logger.info(f'Verification email sent successfully to {user.email}')

    except Exception as e:
        logger.error(
            f'Failed to send verification email for {user.email}: {e}'
        )


def send_verification_email(user, token):
    """Spawns a non-blocking daemon thread to send the verification email in the background."""
    email_thread = threading.Thread(
        target=_send_verification_email_worker,
        args=(user, token),
        daemon=True,
    )
    email_thread.start()