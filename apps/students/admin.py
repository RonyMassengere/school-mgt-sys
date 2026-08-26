from django.contrib import admin
from django.utils import timezone
from django.utils.html import format_html

from .models import RegistrationBatch, StudentProfile


class StudentProfileInline(admin.TabularInline):
    """Inline view to see and navigate to students staged inside a RegistrationBatch."""
    model = StudentProfile
    extra = 0
    fields = ['student_number', 'registration_number', 'user', 'program', 'approval_status']
    readonly_fields = ['student_number', 'registration_number']
    show_change_link = True


@admin.register(RegistrationBatch)
class RegistrationBatchAdmin(admin.ModelAdmin):
    list_display = [
        'batch_code',
        'created_by',
        'status',
        'get_student_count',
        'created_at',
        'submitted_at',
    ]
    list_filter = ['status', 'created_at']
    search_fields = [
        'batch_code',
        'created_by__username',
        'created_by__email',
        'created_by__first_name',
        'created_by__last_name',
    ]
    readonly_fields = ['batch_code', 'created_at']
    inlines = [StudentProfileInline]
    actions = ['mark_as_submitted', 'mark_as_processed']

    @admin.display(description="Total Students")
    def get_student_count(self, obj):
        return obj.students.count()

    @admin.action(description="Submit selected batches for admin approval")
    def mark_as_submitted(self, request, queryset):
        updated = queryset.update(status='SUBMITTED', submitted_at=timezone.now())
        self.message_user(request, f"{updated} batch(es) marked as submitted.")

    @admin.action(description="Mark selected batches as processed")
    def mark_as_processed(self, request, queryset):
        updated = queryset.update(status='PROCESSED')
        self.message_user(request, f"{updated} batch(es) marked as processed.")


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = [
        'get_photo_thumbnail',
        'student_number',
        'registration_number',
        'get_full_name',
        'program',
        'admission_session',
        'approval_status',
        'phone_number',
    ]
    list_display_links = ['student_number', 'registration_number', 'get_full_name']
    list_filter = [
        'approval_status',
        'gender',
        'program',
        'admission_session',
        'batch',
    ]
    search_fields = [
        'student_number',
        'registration_number',
        'national_id',
        'phone_number',
        'user__username',
        'user__first_name',
        'user__last_name',
        'user__email',
    ]
    readonly_fields = [
        'student_number',
        'registration_number',
        'approval_token',
        'approval_date',
        'approved_by',
        'get_passport_preview',
    ]

    fieldsets = (
        ("Account & Batch Info", {
            'fields': ('user', 'batch', 'student_number', 'registration_number')
        }),
        ("Academic Details", {
            'fields': ('program', 'current_class', 'admission_session')
        }),
        ("Personal & Bio Data", {
            'fields': (
                'get_passport_preview',
                'passport_photo',
                'date_of_birth',
                'gender',
                'national_id',
                'phone_number',
            )
        }),
        ("Academic Documents", {
            'classes': ('collapse',),
            'fields': (
                'ple_document',
                'uce_document',
                'uace_document',
                'other_academic_documents',
            )
        }),
        ("Guardian Details", {
            'classes': ('collapse',),
            'fields': ('guardian_name', 'guardian_phone', 'guardian_email')
        }),
        ("Approval Workflow Metadata", {
            'fields': (
                'approval_status',
                'approval_token',
                'rejection_reason',
                'approved_by',
                'approval_date',
            )
        }),
    )

    actions = ['approve_selected_students', 'reject_selected_students']

    @admin.display(description="Full Name")
    def get_full_name(self, obj):
        return obj.user.get_full_name() or obj.user.username

    @admin.display(description="Photo")
    def get_photo_thumbnail(self, obj):
        if obj.passport_photo:
            return format_html(
                '<img src="{}" style="width: 40px; height: 40px; object-fit: cover; border-radius: 50%;" />',
                obj.passport_photo.url
            )
        return "—"

    @admin.display(description="Passport Photo Preview")
    def get_passport_preview(self, obj):
        if obj.passport_photo:
            return format_html(
                '<img src="{}" style="max-width: 180px; max-height: 180px; border-radius: 8px; border: 1px solid #ccc;" />',
                obj.passport_photo.url
            )
        return "No photo uploaded"

    @admin.action(description="Approve selected student registrations")
    def approve_selected_students(self, request, queryset):
        updated = queryset.update(
            approval_status='APPROVED',
            approved_by=request.user,
            approval_date=timezone.now()
        )
        self.message_user(request, f"{updated} student profile(s) approved successfully.")

    @admin.action(description="Reject selected student registrations")
    def reject_selected_students(self, request, queryset):
        updated = queryset.update(
            approval_status='REJECTED',
            approved_by=request.user,
            approval_date=timezone.now()
        )
        self.message_user(request, f"{updated} student profile(s) marked as rejected.")