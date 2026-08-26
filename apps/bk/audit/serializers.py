from rest_framework import serializers
from .models import AuditLog


class AuditLogSerializer(serializers.ModelSerializer):
    timestamp = serializers.DateTimeField(format="%Y-%m-%dT%H:%M:%SZ", read_only=True)

    class Meta:
        model = AuditLog
        fields = (
            'id',
            'timestamp',
            'user',
            'username',
            'email',
            'action',
            'app_label',
            'model_name',
            'object_id',
            'changes',
            'ip_address',
            'path',
            'method',
            'status_code',
            'user_agent',
            'extra',
        )
        read_only_fields = fields
