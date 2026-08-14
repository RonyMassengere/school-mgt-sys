from django.contrib import admin
from .models import AttendanceRecord


@admin.register(AttendanceRecord)
class AttendanceRecordAdmin(admin.ModelAdmin):
    list_display = ('date', 'student', 'stream', 'status')
    list_filter = ('status', 'date')
    search_fields = ('student__admission_number',)
