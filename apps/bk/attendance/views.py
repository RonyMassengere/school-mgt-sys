from rest_framework import generics, status
from rest_framework.response import Response
from .serializers import AttendanceRecordSerializer, BulkAttendanceSerializer
from .models import AttendanceRecord
#from apps.grading.permissions import IsTeacherOfCourseStream
from apps.students.permissions import IsRegistrarOrAdmin
from rest_framework.permissions import IsAuthenticated
from django.db import transaction
from django.apps import apps


class AttendanceBulkRegisterView(generics.CreateAPIView):
    serializer_class = BulkAttendanceSerializer
    permission_classes = [IsAuthenticated]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            created = serializer.save()
        out = AttendanceRecordSerializer(created, many=True).data
        return Response(out, status=status.HTTP_201_CREATED)


class AttendanceSummaryView(generics.GenericAPIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        # If student, return own percentage; if registrar, return class analytics (optional query params)
        user = request.user
        if user.role == 'STUDENT' and getattr(user, 'student_profile', None):
            student = user.student_profile
            total = AttendanceRecord.objects.filter(student=student).count()
            present = AttendanceRecord.objects.filter(student=student, status='PRESENT').count()
            percent = (present / total * 100) if total > 0 else 0
            return Response({'student_id': student.id, 'attendance_percentage': percent}, status=status.HTTP_200_OK)
        elif user.role in ['ADMIN', 'REGISTRAR'] or user.is_superuser:
            # simple analytics: accept stream_id
            stream_id = request.query_params.get('stream_id')
            qs = AttendanceRecord.objects.all()
            if stream_id:
                qs = qs.filter(stream_id=stream_id)
            total = qs.count()
            present = qs.filter(status='PRESENT').count()
            percent = (present / total * 100) if total > 0 else 0
            return Response({'stream_id': stream_id, 'attendance_percentage': percent}, status=status.HTTP_200_OK)
        else:
            return Response({'detail': 'Forbidden'}, status=status.HTTP_403_FORBIDDEN)
