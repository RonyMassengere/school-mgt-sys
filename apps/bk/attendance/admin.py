from django.contrib import admin
from .models import AttendanceRecord


@admin.register(AttendanceRecord)
class AttendanceRecordAdmin(admin.ModelAdmin):
    list_display = [
        'date',
        'get_student_name',
        'get_student_number',
        'student_class',
        'status',
        'remarks',
    ]
    list_filter = ['status', 'student_class', 'date']
    search_fields = [
        'student__student_number',
        'student__registration_number',
        'student__national_id',
        'student__user__username',
        'student__user__first_name',
        'student__user__last_name',
    ]
    date_hierarchy = 'date'
    raw_id_fields = ['student']
    actions = ['mark_present', 'mark_absent', 'mark_late', 'mark_excused']

    @admin.display(description="Student Name")
    def get_student_name(self, obj):
        return obj.student.user.get_full_name() or obj.student.user.username

    @admin.display(description="Student No.")
    def get_student_number(self, obj):
        return obj.student.student_number or obj.student.registration_number or "UNASSIGNED"

    @admin.action(description="Mark selected as PRESENT")
    def mark_present(self, request, queryset):
        updated = queryset.update(status='PRESENT')
        self.message_user(request, f"{updated} attendance record(s) marked as Present.")

    @admin.action(description="Mark selected as ABSENT")
    def mark_absent(self, request, queryset):
        updated = queryset.update(status='ABSENT')
        self.message_user(request, f"{updated} attendance record(s) marked as Absent.")

    @admin.action(description="Mark selected as LATE")
    def mark_late(self, request, queryset):
        updated = queryset.update(status='LATE')
        self.message_user(request, f"{updated} attendance record(s) marked as Late.")

    @admin.action(description="Mark selected as EXCUSED")
    def mark_excused(self, request, queryset):
        updated = queryset.update(status='EXCUSED')
        self.message_user(request, f"{updated} attendance record(s) marked as Excused.")