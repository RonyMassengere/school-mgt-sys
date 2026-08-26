from django.contrib import admin
from .models import GradeRecord


@admin.register(GradeRecord)
class GradeRecordAdmin(admin.ModelAdmin):
    list_display = ('enrollment', 'total_score', 'grade_letter', 'updated_at')
    search_fields = ('enrollment__student__admission_number', 'enrollment__course_assignment__course__code')
