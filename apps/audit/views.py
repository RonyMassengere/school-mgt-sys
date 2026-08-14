from datetime import datetime, time

from django.utils import timezone
from django.db.models import Q

from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from .models import AuditLog
from .serializers import AuditLogSerializer
from apps.accounts.permissions import IsAdminUser


class AuditLogListView(generics.ListAPIView):
    """List view for AuditLog entries with query-parameter filtering.

    Supported query params:
      - user_id: numeric user id
      - action: action string (case-insensitive exact match)
      - app_label: app label of the object
      - model_name: model name of the object
      - start: start date in YYYY-MM-DD
      - end: end date in YYYY-MM-DD
    """

    serializer_class = AuditLogSerializer
    permission_classes = [IsAuthenticated, IsAdminUser]
    queryset = AuditLog.objects.all().order_by("-timestamp")

    def get_queryset(self):
        qs = AuditLog.objects.all().order_by("-timestamp")
        params = self.request.query_params

        user_id = params.get("user_id")
        action = params.get("action")
        app_label = params.get("app_label")
        model_name = params.get("model_name")
        start = params.get("start")
        end = params.get("end")

        # Filter by user id (try direct field then user__id)
        if user_id:
            try:
                qs = qs.filter(user_id=user_id)
            except Exception:
                qs = qs.filter(user__id=user_id)

        # Filter by action (case-insensitive)
        if action:
            qs = qs.filter(action__iexact=action)

        # Filter by app_label (support direct field or content_type relation)
        if app_label:
            if hasattr(AuditLog, "app_label"):
                qs = qs.filter(app_label__iexact=app_label)
            else:
                qs = qs.filter(Q(app_label__iexact=app_label) | Q(content_type__app_label__iexact=app_label))

        # Filter by model_name (support direct field or content_type relation)
        if model_name:
            if hasattr(AuditLog, "model_name"):
                qs = qs.filter(model_name__iexact=model_name)
            else:
                qs = qs.filter(Q(model_name__iexact=model_name) | Q(content_type__model__iexact=model_name))

        # Parse YYYY-MM-DD dates for start/end and apply to timestamp
        from datetime import datetime, time

        def _parse_date(value, end_of_day=False):
            try:
                dt = datetime.strptime(value, "%Y-%m-%d")
            except Exception:
                return None

            if end_of_day:
                dt = datetime.combine(dt.date(), time(23, 59, 59, 999999))
            else:
                dt = datetime.combine(dt.date(), time.min)

            if timezone.is_naive(dt):
                try:
                    dt = timezone.make_aware(dt)
                except Exception:
                    pass
            return dt

        if start:
            start_dt = _parse_date(start, end_of_day=False)
            if start_dt:
                qs = qs.filter(timestamp__gte=start_dt)

        if end:
            end_dt = _parse_date(end, end_of_day=True)
            if end_dt:
                qs = qs.filter(timestamp__lte=end_dt)

        return qs
