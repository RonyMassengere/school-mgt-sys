from rest_framework import permissions
from django.apps import apps


class IsTeacherOfCourseStream(permissions.BasePermission):
    """Allow only teachers assigned to the course stream to modify grades."""

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and (user.role in ['ADMIN', 'TEACHER'] or user.is_superuser))

    def has_object_permission(self, request, view, obj):
        # obj may be GradeRecord or Enrollment; get course assignment
        CourseAssignment = apps.get_model('academics', 'CourseAssignment')
        try:
            teacher_profile = request.user.teacher_profile
        except Exception:
            return False
        ca = None
        if hasattr(obj, 'enrollment'):
            ca = obj.enrollment.course_assignment
        elif hasattr(obj, 'course_assignment'):
            ca = obj.course_assignment
        elif isinstance(obj, CourseAssignment):
            ca = obj
        if not ca:
            return False
        return ca.teacher_id == teacher_profile.id or request.user.is_superuser
