from django.contrib import admin
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _
from .models import StudentProfile, Enrollment, RegistrationBatch


class EnrollmentInline(admin.TabularInline):
    model = Enrollment
    extra = 1
    raw_id_fields = ('class_stream',)
    fields = ('class_stream', 'enrollment_date', 'is_active')


class StudentProfileInline(admin.TabularInline):
    model = StudentProfile
    extra = 0
    fields = ('student_number', 'get_full_name', 'course_code', 'approval_status_badge')
    readonly_fields = ('student_number', 'get_full_name', 'course_code', 'approval_status_badge')
    can_delete = False
    show_change_link = True

    @admin.display(description='Full Name')
    def get_full_name(self, obj):
        if obj.user:
            return obj.user.get_full_name() or obj.user.username
        return "-"

    @admin.display(description='Status')
    def approval_status_badge(self, obj):
        colors = {
            'PENDING': '#ffc107',
            'APPROVED': '#28a745',
            'REJECTED': '#dc3545',
        }
        color = colors.get(obj.approval_status, '#6c757d')
        return format_html(
            '<span style="background-color: {}; color: #fff; padding: 3px 8px; '
            'border-radius: 3px; font-weight: bold; font-size: 11px;">{}</span>',
            color,
            obj.get_approval_status_display() if hasattr(obj, 'get_approval_status_display') else obj.approval_status
        )


@admin.register(RegistrationBatch)
class RegistrationBatchAdmin(admin.ModelAdmin):
    list_display = (
        'batch_code',
        'created_by',
        'status_badge',
        'get_student_count',
        'submitted_at',
        'created_at',
    )
    list_filter = ('status', 'submitted_at', 'created_at')
    search_fields = (
        'batch_code',
        'created_by__username',
        'created_by__first_name',
        'created_by__last_name',
    )
    raw_id_fields = ('created_by',)
    inlines = [StudentProfileInline]
    # Removed 'updated_at' from readonly_fields
    readonly_fields = ('batch_code', 'submitted_at', 'created_at')
    actions = ['approve_selected_batches', 'reject_selected_batches']

    @admin.display(description='Status')
    def status_badge(self, obj):
        colors = {
            'DRAFT': '#6c757d',
            'SUBMITTED': '#17a2b8',
            'APPROVED': '#28a745',
            'REJECTED': '#dc3545',
        }
        color = colors.get(obj.status, '#6c757d')
        return format_html(
            '<span style="background-color: {}; color: #fff; padding: 3px 8px; '
            'border-radius: 3px; font-weight: bold; font-size: 11px;">{}</span>',
            color,
            obj.get_status_display() if hasattr(obj, 'get_status_display') else obj.status
        )

    @admin.display(description='Total Students')
    def get_student_count(self, obj):
        return obj.students.count()

    @admin.action(description="Approve selected batches and all contained profiles")
    def approve_selected_batches(self, request, queryset):
        count = 0
        for batch in queryset:
            batch.status = 'APPROVED'
            batch.save()
            batch.students.update(approval_status='APPROVED')
            count += 1
        self.message_user(request, f"Successfully approved {count} batch(es) and updated student profiles.")

    @admin.action(description="Reject selected batches and all contained profiles")
    def reject_selected_batches(self, request, queryset):
        count = 0
        for batch in queryset:
            batch.status = 'REJECTED'
            batch.save()
            batch.students.update(approval_status='REJECTED')
            count += 1
        self.message_user(request, f"Successfully rejected {count} batch(es) and updated student profiles.")

@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    # --- Display Settings ---
    list_display = (
        'student_number',
        'get_full_name',
        'registration_number',
        'batch',
        'course_code',
        'current_stream',
        'approval_status_badge',
        'admission_date',
    )
    list_display_links = ('student_number', 'get_full_name')
    list_filter = (
        'approval_status',
        'batch',
        'course_code',
        'intake_month',
        'gender',
        'admission_date',
        'current_stream',
    )
    search_fields = (
        'student_number',
        'registration_number',
        'batch__batch_code',
        'user__username',
        'user__first_name',
        'user__last_name',
        'user__email',
        'national_id',
        'phone_number',
    )
    raw_id_fields = ('user', 'batch', 'current_stream')
    inlines = [EnrollmentInline]
    readonly_fields = (
        'approval_token',
        'passport_photo_preview',
        'ple_doc_link',
        'uce_doc_link',
        'uace_doc_link',
        'other_docs_link',
    )
    actions = ['approve_students', 'reject_students', 'reset_to_pending']

    # --- Form Layout ---
    fieldsets = (
        (_('Account & Identifiers'), {
            'fields': (
                'user',
                'batch',
                'student_number',
                'registration_number',
            )
        }),
        (_('Academic Placement'), {
            'fields': (
                'course_code',
                'intake_month',
                'admission_date',
                'current_stream',
            )
        }),
        (_('Personal Information'), {
            'fields': (
                'passport_photo',
                'passport_photo_preview',
                'date_of_birth',
                'gender',
                'national_id',
                'phone_number',
            )
        }),
        (_('Academic Documents'), {
            'classes': ('collapse',),
            'fields': (
                'ple_document',
                'ple_doc_link',
                'uce_document',
                'uce_doc_link',
                'uace_document',
                'uace_doc_link',
                'other_academic_documents',
                'other_docs_link',
            )
        }),
        (_('Guardian / Next of Kin Information'), {
            'classes': ('collapse',),
            'fields': (
                'guardian_name',
                'guardian_phone',
                'guardian_email',
            )
        }),
        (_('Approval & Security'), {
            'fields': (
                'approval_status',
                'approval_token',
            )
        }),
    )

    # --- Custom Displays & Helper Methods ---

    @admin.display(description='Full Name', ordering='user__first_name')
    def get_full_name(self, obj):
        if obj.user:
            return obj.user.get_full_name() or obj.user.username
        return "-"

    @admin.display(description='Status')
    def approval_status_badge(self, obj):
        colors = {
            'PENDING': '#ffc107',   # Amber
            'APPROVED': '#28a745',  # Green
            'REJECTED': '#dc3545',  # Red
        }
        color = colors.get(obj.approval_status, '#6c757d')
        return format_html(
            '<span style="background-color: {}; color: #fff; padding: 3px 8px; '
            'border-radius: 3px; font-weight: bold; font-size: 11px;">{}</span>',
            color,
            obj.get_approval_status_display()
        )

    @admin.display(description='Photo Preview')
    def passport_photo_preview(self, obj):
        if obj.passport_photo:
            return format_html(
                '<img src="{}" style="max-height: 120px; max-width: 120px; border-radius: 4px;" />',
                obj.passport_photo.url
            )
        return "No photo uploaded"

    def _get_file_link(self, file_field):
        if file_field:
            return format_html(
                '<a href="{}" target="_blank" rel="noopener noreferrer">Download / View File</a>',
                file_field.url
            )
        return "No document attached"

    @admin.display(description='PLE Document Link')
    def ple_doc_link(self, obj):
        return self._get_file_link(obj.ple_document)

    @admin.display(description='UCE Document Link')
    def uce_doc_link(self, obj):
        return self._get_file_link(obj.uce_document)

    @admin.display(description='UACE Document Link')
    def uace_doc_link(self, obj):
        return self._get_file_link(obj.uace_document)

    @admin.display(description='Other Documents Link')
    def other_docs_link(self, obj):
        return self._get_file_link(obj.other_academic_documents)

    # --- Bulk Admin Actions ---

    @admin.action(description="Mark selected profiles as Approved")
    def approve_students(self, request, queryset):
        updated = queryset.update(approval_status='APPROVED')
        self.message_user(request, f"Successfully approved {updated} student profile(s).")

    @admin.action(description="Mark selected profiles as Rejected")
    def reject_students(self, request, queryset):
        updated = queryset.update(approval_status='REJECTED')
        self.message_user(request, f"Successfully rejected {updated} student profile(s).")

    @admin.action(description="Reset status to Pending")
    def reset_to_pending(self, request, queryset):
        updated = queryset.update(approval_status='PENDING')
        self.message_user(request, f"Reset status for {updated} student profile(s) to Pending.")


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ('student', 'class_stream', 'enrollment_date', 'is_active')
    list_filter = ('is_active', 'enrollment_date', 'class_stream')
    search_fields = (
        'student__student_number',
        'student__user__first_name',
        'student__user__last_name',
        'class_stream__name',
    )
    raw_id_fields = ('student', 'class_stream')
    date_hierarchy = 'enrollment_date'