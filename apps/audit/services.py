from django.db import transaction
from .models import AuditLog


def _get_request_meta(request):
    if not request:
        return {}
    ip = None
    # X-Forwarded-For may contain client IPs
    xff = request.META.get('HTTP_X_FORWARDED_FOR')
    if xff:
        ip = xff.split(',')[0].strip()
    else:
        ip = request.META.get('REMOTE_ADDR')
    return {
        'ip_address': ip,
        'path': request.path,
        'method': request.method,
        'user_agent': request.META.get('HTTP_USER_AGENT', ''),
    }


def create_audit_log(request=None, user=None, action='REQUEST', app_label=None, model_name=None, object_id=None, changes=None, status_code=None, extra=None):
    meta = _get_request_meta(request)
    user_obj = user if user is not None else (getattr(request, 'user', None) if request is not None else None)
    username = None
    email = None
    if user_obj and getattr(user_obj, 'is_authenticated', False):
        username = getattr(user_obj, 'username', None)
        email = getattr(user_obj, 'email', None)
    with transaction.atomic():
        log = AuditLog.objects.create(
            user=user_obj if getattr(user_obj, 'is_authenticated', False) else None,
            username=username,
            email=email,
            action=action,
            app_label=app_label,
            model_name=model_name,
            object_id=object_id,
            changes=changes,
            status_code=status_code,
            extra=extra,
            ip_address=meta.get('ip_address'),
            path=meta.get('path'),
            method=meta.get('method'),
            user_agent=meta.get('user_agent'),
        )
    return log
