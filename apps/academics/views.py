from rest_framework import generics, permissions
from .models import AcademicSession, Term, ClassLevel, ClassStream, Course, CourseAssignment
from .serializers import (
    AcademicSessionSerializer,
    TermSerializer,
    ClassLevelSerializer,
    ClassStreamSerializer,
    CourseSerializer,
    CourseAssignmentSerializer,
)
from apps.accounts.permissions import IsRegistrar
from django.db import transaction


class AcademicSessionListCreateView(generics.ListCreateAPIView):
    queryset = AcademicSession.objects.all()
    serializer_class = AcademicSessionSerializer
    permission_classes = [permissions.IsAuthenticated, IsRegistrar]


class TermListCreateView(generics.ListCreateAPIView):
    queryset = Term.objects.select_related('session').all()
    serializer_class = TermSerializer
    permission_classes = [permissions.IsAuthenticated, IsRegistrar]


class ClassLevelListCreateView(generics.ListCreateAPIView):
    queryset = ClassLevel.objects.all()
    serializer_class = ClassLevelSerializer
    permission_classes = [permissions.IsAuthenticated, IsRegistrar]


class ClassStreamListCreateView(generics.ListCreateAPIView):
    queryset = ClassStream.objects.select_related('class_level').all()
    serializer_class = ClassStreamSerializer
    permission_classes = [permissions.IsAuthenticated, IsRegistrar]


class CourseListCreateView(generics.ListCreateAPIView):
    queryset = Course.objects.all()
    serializer_class = CourseSerializer
    permission_classes = [permissions.IsAuthenticated, IsRegistrar]


class CourseAssignmentListCreateView(generics.ListCreateAPIView):
    queryset = CourseAssignment.objects.select_related('teacher', 'course', 'stream', 'term').all()
    serializer_class = CourseAssignmentSerializer
    permission_classes = [permissions.IsAuthenticated, IsRegistrar]

    def perform_create(self, serializer):
        # Ensure atomic creation and respect unique_together
        with transaction.atomic():
            serializer.save()
