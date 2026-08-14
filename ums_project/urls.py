from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/v1/accounts/', include('apps.accounts.urls')),
    path('api/v1/academics/', include('apps.academics.urls')),
    path('api/v1/teachers/', include('apps.teachers.urls')),
    path('api/v1/students/', include('apps.students.urls')),
    path('api/v1/grading/', include('apps.grading.urls')),
    path('api/v1/finance/', include('apps.finance.urls')),
    path('api/v1/attendance/', include('apps.attendance.urls')),
    path('api/v1/audit/', include('apps.audit.urls')),
]
