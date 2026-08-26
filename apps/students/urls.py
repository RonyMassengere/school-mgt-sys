from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import RegistrarStudentViewSet, AdminStudentViewSet

app_name = 'students'

router = DefaultRouter()

# Registrar Endpoints -> /api/v1/students/registrar/
router.register(r'registrar', RegistrarStudentViewSet, basename='registrar-students')

# Admin Review & Approval Endpoints -> /api/v1/students/admin/
router.register(r'admin', AdminStudentViewSet, basename='admin-students')

urlpatterns = [
    path('', include(router.urls)),
]