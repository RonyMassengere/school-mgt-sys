from django.urls import path
from .views import TeacherProfileListCreateView, AssignedCoursesView

urlpatterns = [
    path('profiles/', TeacherProfileListCreateView.as_view(), name='teachers_profiles'),
    path('assigned-courses/', AssignedCoursesView.as_view(), name='teachers_assigned_courses'),
]
