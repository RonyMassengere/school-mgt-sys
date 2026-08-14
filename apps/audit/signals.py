from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.forms.models import model_to_dict
from django.apps import apps
from .services import create_audit_log

IGNORE_APPS = {'audit', 'sessions', 'admin', 'contenttypes'}


def _should_log(sender):
    # Skip auto created models and internal apps
    app_label = getattr(sender._meta, 'app_label', None)
    if not app_label or app_label in IGNORE_APPS:
        return False
    if getattr(sender._meta, 'auto_created', False):
        return False
    return True


@receiver(post_save)
def on_model_save(sender, instance, created, **kwargs):
    try:
        if not _should_log(sender):
            return
        action = 'CREATE' if created else 'UPDATE'
        app_label = sender._meta.app_label
        model_name = sender._meta.model_name
        object_id = getattr(instance, 'pk', None)
        try:
            changes = model_to_dict(instance)
        except Exception:
            changes = None
        # no request context available here; log without request
        create_audit_log(request=None, user=None, action=action, app_label=app_label, model_name=model_name, object_id=str(object_id), changes=changes)
    except Exception:
        # never let logging break the app
        return


@receiver(post_delete)
def on_model_delete(sender, instance, **kwargs):
    try:
        if not _should_log(sender):
            return
        action = 'DELETE'
        app_label = sender._meta.app_label
        model_name = sender._meta.model_name
        object_id = getattr(instance, 'pk', None)
        try:
            changes = model_to_dict(instance)
        except Exception:
            changes = None
        create_audit_log(request=None, user=None, action=action, app_label=app_label, model_name=model_name, object_id=str(object_id), changes=changes)
    except Exception:
        return
