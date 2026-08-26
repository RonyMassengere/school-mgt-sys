from django.contrib import admin
from .models import TeacherProfile


@admin.register(TeacherProfile)
class TeacherProfileAdmin(admin.ModelAdmin):
    list_display = ('employee_number', 'user', 'qualification', 'department')
    search_fields = ('employee_number', 'user__email', 'user__username')
