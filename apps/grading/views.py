from rest_framework import generics, status
from rest_framework.response import Response
from .serializers import GradeRecordSerializer, BulkGradeUpsertSerializer
from .models import GradeRecord
from .permissions import IsTeacherOfCourseStream
from rest_framework.permissions import IsAuthenticated
from django.db import transaction
from django.shortcuts import get_object_or_404
from apps.students.models import Enrollment
from django.apps import apps


class BulkGradeUpsertView(generics.CreateAPIView):
    serializer_class = BulkGradeUpsertSerializer
    permission_classes = [IsAuthenticated, IsTeacherOfCourseStream]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            created = serializer.save()
        out = GradeRecordSerializer(created, many=True).data
        return Response(out, status=status.HTTP_200_OK)


class StudentTranscriptView(generics.RetrieveAPIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, student_id):
        # allow only registrar/admin or the student themselves
        user = request.user
        StudentProfile = apps.get_model('students', 'StudentProfile')
        student = get_object_or_404(StudentProfile, pk=student_id)
        if not (user.is_superuser or user.role in ['ADMIN', 'REGISTRAR'] or (user.role == 'STUDENT' and getattr(user, 'student_profile', None) and user.student_profile.id == student.id)):
            return Response({'detail': 'Forbidden'}, status=status.HTTP_403_FORBIDDEN)
        # aggregate grade records for student
        enrollments = student.enrollments.select_related('course_assignment__course', 'course_assignment__term').all()
        data = []
        for enroll in enrollments:
            grade = getattr(enroll, 'grade', None)
            data.append({
                'course': enroll.course_assignment.course.code,
                'course_title': enroll.course_assignment.course.title,
                'term': enroll.course_assignment.term.name,
                'ca_score': grade.ca_score if grade else None,
                'exam_score': grade.exam_score if grade else None,
                'total_score': grade.total_score if grade else None,
                'grade_letter': grade.grade_letter if grade else None,
            })
        return Response({'transcript': data}, status=status.HTTP_200_OK)
