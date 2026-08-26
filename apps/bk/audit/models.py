from django.db import models
from django.conf import settings

try:
    # Django 3.1+ provides JSONField
    from django.db.models import JSONField
except Exception:
    # fallback for older versions
    from django.contrib.postgres.fields import JSONField


class AuditLog(models.Model):
    id = models.BigAutoField(primary_key=True)
    ACTION_CHOICES = (
        ('REQUEST', 'Request'),
        ('CREATE', 'Create'),
        ('UPDATE', 'Update'),
        ('DELETE', 'Delete'),
        ('LOGIN', 'Login'),
        ('LOGOUT', 'Logout'),
        ('AUTH_FAILURE', 'Auth Failure'),
    )

    timestamp = models.DateTimeField(auto_now_add=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    username = models.CharField(max_length=150, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)

    action = models.CharField(max_length=32, choices=ACTION_CHOICES)
    app_label = models.CharField(max_length=128, blank=True, null=True)
    model_name = models.CharField(max_length=128, blank=True, null=True)
    object_id = models.CharField(max_length=255, blank=True, null=True)
    changes = JSONField(blank=True, null=True)

    ip_address = models.GenericIPAddressField(blank=True, null=True)
    path = models.CharField(max_length=1024, blank=True, null=True)
    method = models.CharField(max_length=16, blank=True, null=True)
    status_code = models.IntegerField(blank=True, null=True)
    user_agent = models.TextField(blank=True, null=True)

    extra = JSONField(blank=True, null=True)

    class Meta:
        ordering = ('-timestamp',)
        indexes = [
            models.Index(fields=['timestamp']),
            models.Index(fields=['user']),
            models.Index(fields=['app_label']),
            models.Index(fields=['model_name']),
        ]

    def __str__(self):
        who = self.username or (self.user.email if self.user else 'anonymous')
        return f"{self.timestamp.isoformat()} {who} {self.action} {self.app_label}.{self.model_name} {self.object_id or ''}"