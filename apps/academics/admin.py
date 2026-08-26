from django.contrib import admin
from django.utils import timezone
from .models import (
    Faculty,
    Program,
    AcademicSession,
    Semester,
    Class,
    Course,
    CourseEnrollment,
    CurriculumUnit,
    SemesterRegistration,
)


# --- Inlines ---

class ProgramInline(admin.TabularInline):
    model = Program
    extra = 1


class SemesterInline(admin.TabularInline):
    model = Semester
    extra = 1


class CurriculumUnitInline(admin.TabularInline):
    model = CurriculumUnit
    extra = 1
    autocomplete_fields = ['course']


class CourseEnrollmentInline(admin.TabularInline):
    model = CourseEnrollment
    extra = 1
    autocomplete_fields = ['course']


# --- ModelAdmins ---

@admin.register(Faculty)
class FacultyAdmin(admin.ModelAdmin):
    list_display = ('name', 'code')
    search_fields = ('name', 'code')
    inlines = [ProgramInline]


@admin.register(Program)
class ProgramAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'faculty', 'duration_years')
    list_filter = ('faculty', 'duration_years')
    search_fields = ('name', 'code', 'faculty__name')
    inlines = [CurriculumUnitInline]


@admin.register(AcademicSession)
class AcademicSessionAdmin(admin.ModelAdmin):
    list_display = ('name', 'start_date', 'end_date', 'is_current')
    list_filter = ('is_current',)
    search_fields = ('name',)
    actions = ['make_current']
    inlines = [SemesterInline]

    @admin.action(description="Mark selected academic session as current")
    def make_current(self, request, queryset):
        if queryset.count() == 1:
            session = queryset.first()
            session.is_current = True
            session.save()
            self.message_user(request, f"{session.name} set as current session.")
        else:
            self.message_user(request, "Please select exactly one session to set as current.", level='error')


@admin.register(Semester)
class SemesterAdmin(admin.ModelAdmin):
    list_display = ('name', 'session', 'start_date', 'end_date', 'registration_deadline', 'is_current', 'is_closed', 'is_registration_open_status')
    list_filter = ('is_current', 'is_closed', 'session')
    search_fields = ('name', 'session__name')
    actions = ['close_semesters', 'make_current']

    @admin.display(boolean=True, description="Registration Open")
    def is_registration_open_status(self, obj):
        return obj.is_registration_open

    @admin.action(description="Close selected semesters")
    def close_semesters(self, request, queryset):
        updated = queryset.update(is_closed=True)
        self.message_user(request, f"{updated} semester(s) marked as closed.")

    @admin.action(description="Mark selected semester as current")
    def make_current(self, request, queryset):
        if queryset.count() == 1:
            sem = queryset.first()
            sem.is_current = True
            sem.save()
            self.message_user(request, f"{sem} set as current semester.")
        else:
            self.message_user(request, "Please select exactly one semester to set as current.", level='error')


try:
    admin.site.unregister(Class)
except admin.sites.NotRegistered:
    pass

@admin.register(Class)
class ClassAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'program', 'session', 'semester')
    list_filter = ('program', 'session', 'semester')
    search_fields = ('name', 'code', 'program__name', 'program__code')

    


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ('code', 'title', 'credit_hours')
    list_filter = ()
    search_fields = ('code', 'title')


@admin.register(CurriculumUnit)
class CurriculumUnitAdmin(admin.ModelAdmin):
    list_display = ('course', 'program', 'session', 'semester')
    list_filter = ('program', 'session', 'semester')
    search_fields = ('course__code', 'course__title', 'program__code', 'program__name', 'session__name', 'semester__name')
    autocomplete_fields = ['program', 'course', 'session', 'semester']


@admin.register(SemesterRegistration)
class SemesterRegistrationAdmin(admin.ModelAdmin):
    list_display = ('student', 'session', 'semester', 'student_class', 'status', 'created_at')
    list_filter = ('status', 'session', 'semester', 'student_class')
    search_fields = ('student__user__username', 'student__registration_number', 'student__user__first_name', 'student__user__last_name', 'session__name')
    autocomplete_fields = ['student', 'session', 'semester', 'student_class']
    inlines = [CourseEnrollmentInline]


@admin.register(CourseEnrollment)
class CourseEnrollmentAdmin(admin.ModelAdmin):
    list_display = ('get_student', 'course', 'get_semester', 'status', 'is_retake', 'grade', 'enrolled_at')
    list_filter = ('status', 'is_retake', 'semester_registration__semester')
    search_fields = (
        'course__code',
        'course__title',
        'semester_registration__student__registration_number',
        'semester_registration__student__user__username',
    )
    autocomplete_fields = ['semester_registration', 'course']

    @admin.display(description="Student", ordering='semester_registration__student')
    def get_student(self, obj):
        return obj.semester_registration.student

    @admin.display(description="Semester", ordering='semester_registration__semester')
    def get_semester(self, obj):
        return obj.semester_registration.semester