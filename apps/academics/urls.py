from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    FacultyViewSet,
    ProgramViewSet,
    AcademicSessionViewSet,
    SemesterViewSet,
    ClassViewSet,
    CourseViewSet,
    CourseEnrollmentViewSet,
    CurriculumUnitViewSet,
    SemesterRegistrationViewSet,
)

router = DefaultRouter()
router.register(r'faculties', FacultyViewSet, basename='faculty')
router.register(r'programs', ProgramViewSet, basename='program')
router.register(r'academic-sessions', AcademicSessionViewSet, basename='academic-session')
router.register(r'semesters', SemesterViewSet, basename='semester')
router.register(r'classes', ClassViewSet, basename='class')
router.register(r'courses', CourseViewSet, basename='course')
router.register(r'enrollments', CourseEnrollmentViewSet, basename='course-enrollment')
router.register(r'curriculum-units', CurriculumUnitViewSet, basename='curriculumunit')
router.register(r'semester-registrations', SemesterRegistrationViewSet, basename='semesterregistration')

urlpatterns = [
    path('', include(router.urls)),
]
