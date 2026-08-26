import logging
import threading
from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string

logger = logging.getLogger(__name__)


def _send_registrar_submission_admin_email_worker(batch, registrar):
    """Background worker sending batch approval notification to system admin(s)."""
    try:
        registrar_name = (
            registrar.get_full_name().strip()
            if hasattr(registrar, 'get_full_name') and registrar.get_full_name().strip()
            else getattr(registrar, 'first_name', registrar.username)
        )

        pending_count = batch.students.filter(approval_status='PENDING').count()
        domain = getattr(settings, 'SITE_URL', 'http://127.0.0.1:8000')
        admin_review_url = f"{domain}/api/v1/students/admin/pending-summary/"

        context = {
            'registrar_name': registrar_name,
            'batch_code': batch.batch_code,
            'pending_count': pending_count,
            'admin_review_url': admin_review_url,
        }

        # Short plain text message
        plain_message = (
            f"Hello Admin,\n\n"
            f"Registrar {registrar_name} has submitted batch '{batch.batch_code}' "
            f"containing {pending_count} student profile(s) pending your review and approval.\n\n"
            f"Review Pending Approvals: {admin_review_url}\n"
        )

        html_body = render_to_string('students/admin_pending_approval_email.html', context)

        # Admin email target (defaults to settings.ADMINS or DEFAULT_FROM_EMAIL)
        admin_emails = [admin[1] for admin in getattr(settings, 'ADMINS', [])]
        if not admin_emails:
            admin_emails = [getattr(settings, 'DEFAULT_FROM_EMAIL', 'nsambaronald58@gmail.com')]

        send_mail(
            subject=f"Action Required: {pending_count} Student Profile(s) Pending Approval ({batch.batch_code})",
            message=plain_message,
            from_email=getattr(settings, 'DEFAULT_FROM_EMAIL', 'nsambaronald58@gmail.com'),
            recipient_list=admin_emails,
            html_message=html_body,
            fail_silently=False,
        )
        logger.info(f"Admin pending approval notice dispatched for batch {batch.batch_code}")

    except Exception as e:
        logger.error(f"Failed to send admin submission notice for batch {batch.batch_code}: {e}")


def send_registrar_submission_admin_email(batch, registrar):
    """Spawns a background daemon thread notifying Admin of pending approvals."""
    threading.Thread(
        target=_send_registrar_submission_admin_email_worker,
        args=(batch, registrar),
        daemon=True,
    ).start()