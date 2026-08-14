from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import RegistrarStudentViewSet, AdminStudentReviewViewSet

app_name = 'students'

router = DefaultRouter()

# Registrar Endpoints -> /api/v1/students/registrar/
router.register(r'registrar', RegistrarStudentViewSet, basename='registrar-students')

# Admin Review & Approval Endpoints -> /api/v1/students/admin-review/
router.register(r'admin-review', AdminStudentReviewViewSet, basename='admin-student-review')

urlpatterns = [
    path('', include(router.urls)),
]