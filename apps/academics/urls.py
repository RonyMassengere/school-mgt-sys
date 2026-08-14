from django.urls import path
from .views import (
    AcademicSessionListCreateView,
    TermListCreateView,
    ClassLevelListCreateView,
    ClassStreamListCreateView,
    CourseListCreateView,
    CourseAssignmentListCreateView,
)

urlpatterns = [
    path('sessions/', AcademicSessionListCreateView.as_view(), name='academics_sessions'),
    path('terms/', TermListCreateView.as_view(), name='academics_terms'),
    path('class-levels/', ClassLevelListCreateView.as_view(), name='academics_class_levels'),
    path('streams/', ClassStreamListCreateView.as_view(), name='academics_streams'),
    path('courses/', CourseListCreateView.as_view(), name='academics_courses'),
    path('assignments/', CourseAssignmentListCreateView.as_view(), name='academics_assignments'),
]
