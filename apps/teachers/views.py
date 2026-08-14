from rest_framework import generics, permissions
from rest_framework.response import Response
from .models import TeacherProfile
from .serializers import TeacherProfileSerializer, AssignedCourseSerializer
from apps.accounts.permissions import IsAdminUser, IsRegistrar, IsTeacher
from django.apps import apps


class TeacherProfileListCreateView(generics.ListCreateAPIView):
    queryset = TeacherProfile.objects.select_related('user').all()
    serializer_class = TeacherProfileSerializer
    permission_classes = [permissions.IsAuthenticated, (IsAdminUser | IsRegistrar)]


class AssignedCoursesView(generics.ListAPIView):
    serializer_class = AssignedCourseSerializer
    permission_classes = [permissions.IsAuthenticated, IsTeacher]

    def get_queryset(self):
        # return list of CourseAssignment objects for current teacher in active term
        TeacherProfile = apps.get_model('teachers', 'TeacherProfile')
        CourseAssignment = apps.get_model('academics', 'CourseAssignment')
        try:
            profile = self.request.user.teacher_profile
        except TeacherProfile.DoesNotExist:
            return CourseAssignment.objects.none()
        # filter by term is_current
        return CourseAssignment.objects.select_related('course', 'stream', 'term').filter(teacher=profile, term__is_current=True)

    def list(self, request, *args, **kwargs):
        qs = self.get_queryset()
        data = [AssignedCourseSerializer.from_assignment(obj) for obj in qs]
        return Response(data)
