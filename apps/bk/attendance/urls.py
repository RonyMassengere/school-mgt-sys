from django.urls import path
from .views import AttendanceBulkRegisterView, AttendanceSummaryView

urlpatterns = [
    path('register/', AttendanceBulkRegisterView.as_view(), name='attendance_register'),
    path('summary/', AttendanceSummaryView.as_view(), name='attendance_summary'),
]
