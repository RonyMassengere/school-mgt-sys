from asyncio import exceptions

from django.db import models, transaction
from django.utils import timezone
from django.core.exceptions import ValidationError


class Faculty(models.Model):
    name = models.CharField(max_length=128, unique=True)
    code = models.CharField(max_length=16, unique=True)  # e.g., FST
    

    class Meta:
        verbose_name_plural = "Faculties"

    def __str__(self):
        return f"{self.name} ({self.code})"


class Program(models.Model):
    faculty = models.ForeignKey(Faculty, on_delete=models.CASCADE, related_name='programs')
    name = models.CharField(max_length=128)  # e.g., Bachelor of Science in Computer Science
    code = models.CharField(max_length=16, unique=True)  # e.g., BSCS
    duration_years = models.PositiveIntegerField(default=3)

    def __str__(self):
        return f"{self.name} ({self.code})"


class AcademicSession(models.Model):
    name = models.CharField(max_length=32, unique=True)  # e.g., 2026/2027
    start_date = models.DateField()
    end_date = models.DateField()
    is_current = models.BooleanField(default=False)

    class Meta:
        ordering = ('-start_date',)

    def clean(self):
        if self.start_date and self.end_date and self.start_date > self.end_date:
            raise ValidationError('start_date must be before end_date')

    def save(self, *args, **kwargs):
        self.clean()
        with transaction.atomic():
            if self.is_current:
                AcademicSession.objects.filter(is_current=True).exclude(pk=self.pk).update(is_current=False)
            super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Semester(models.Model):
    session = models.ForeignKey(AcademicSession, on_delete=models.CASCADE, related_name='semesters', null=True, blank=True)
    name = models.CharField(max_length=32)  # e.g., Semester I, Semester II
    start_date = models.DateField()
    end_date = models.DateField()
    registration_deadline = models.DateTimeField(null=True, blank=True)
    is_current = models.BooleanField(default=False)
    is_closed = models.BooleanField(default=False)

    class Meta:
        unique_together = ('session', 'name')
        ordering = ('-start_date',)

    def clean(self):
        if self.start_date and self.end_date and self.start_date > self.end_date:
            raise ValidationError('start_date must be before end_date')

    def save(self, *args, **kwargs):
        self.clean()
        with transaction.atomic():
            if self.is_current:
                Semester.objects.filter(is_current=True).exclude(pk=self.pk).update(is_current=False)
            super().save(*args, **kwargs)

    @property
    def is_registration_open(self):
        if self.is_closed or not self.is_current:
            return False
        if self.registration_deadline and timezone.now() > self.registration_deadline:
            return False
        return True

    def __str__(self):
        return f"{self.session.name} - {self.name}"


from django.db import models, transaction
from django.core.exceptions import ValidationError


class Class(models.Model):
    program = models.ForeignKey(Program, on_delete=models.CASCADE, related_name='classes', blank=True,null=True)
    session = models.ForeignKey(AcademicSession, on_delete=models.CASCADE, related_name='classes', blank=True, null=True)
    semester = models.ForeignKey(Semester, on_delete=models.CASCADE, related_name='classes', blank=True, null=True)
    name = models.CharField(max_length=64)  # e.g., Year 1 - Stream A
    code = models.CharField(max_length=32)  # e.g., CS-Y1A

    class Meta:
        verbose_name_plural = "Classes"
        # Prevents duplicate class codes for the same program, session, and semester
        unique_together = ('program', 'session', 'semester', 'code')

    def clean(self):
        # Validate that semester belongs to the assigned session
        if self.semester and self.session and self.semester.session != self.session:
            raise ValidationError({'semester': 'Selected semester does not belong to the selected academic session.'})

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)

    def __str__(self):
        sem_str = f" - {self.semester.name}" if self.semester else ""
        return f"{self.name} ({self.code}){sem_str}"



class Course(models.Model):
    code = models.CharField(max_length=32, unique=True)  # e.g., CSC1101
    title = models.CharField(max_length=128)
    description = models.TextField(blank=True)
    credit_hours = models.DecimalField(max_digits=4, decimal_places=1, default=3.0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Course'
        verbose_name_plural = 'Courses'

    def clean(self):
        if not self.code:
            raise ValidationError({'code': 'Course code is required.'})

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.code} - {self.title}"


class CourseEnrollment(models.Model):
    APPROVAL_CHOICES = (
        ('PENDING', 'Pending approval'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
    )
    STATUS_CHOICES = (
        ('REGISTERED', 'Registered'),
        ('DROPPED', 'Dropped'),
        ('COMPLETED', 'Completed'),
        ('FAILED', 'Failed'),
    )

    # Link enrollments to the authoritative SemesterRegistration record.
    semester_registration = models.ForeignKey(
        'SemesterRegistration', on_delete=models.CASCADE, related_name='course_enrollments'
    )
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='enrollments')
    is_retake = models.BooleanField(default=False)
    grade = models.CharField(max_length=8, blank=True, null=True)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default='REGISTERED')
    approval_status = models.CharField(max_length=16, choices=APPROVAL_CHOICES, default='PENDING')
    rejection_reason = models.TextField(blank=True)
    approved_by = models.ForeignKey(
        'accounts.User', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='approved_course_enrollments'
    )
    approval_date = models.DateTimeField(null=True, blank=True)
    enrolled_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('semester_registration', 'course')

    def clean(self):
        # Ensure the linked registration's semester allows registration when
        # creating an active registration.
        if self.semester_registration and self.status == 'REGISTERED':
            sem = self.semester_registration.semester
            if sem and not sem.is_registration_open:
                raise ValidationError('Registration for this semester is closed.')

    def __str__(self):
        try:
            return f"{self.semester_registration.student} - {self.course.code} ({self.semester_registration.semester.name})"
        except Exception:
            return f"{self.course.code} (unattached registration)"


class CurriculumUnit(models.Model):
    program = models.ForeignKey(
        'Program', 
        on_delete=models.CASCADE, 
        related_name='curriculum_units'
    )
    course = models.ForeignKey(
        'Course', 
        on_delete=models.CASCADE, 
        related_name='curriculum_units'
    )
    session = models.ForeignKey(
        'AcademicSession',
        on_delete=models.CASCADE,
        related_name='curriculum_units',
        null=True,
        blank=True,
    )
    semester = models.ForeignKey(
        'Semester',
        on_delete=models.CASCADE,
        related_name='curriculum_units',
        null=True,
        blank=True,
    )

    class Meta:
        unique_together = ('program', 'course', 'session', 'semester')
        verbose_name = "Curriculum Unit"
        verbose_name_plural = "Curriculum Units"

    def clean(self):
        if self.semester and self.session and self.semester.session_id != self.session_id:
            raise ValidationError({'semester': 'Selected semester must belong to the selected academic session.'})

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)

    @property
    def semester_label(self):
        return self.semester.name if self.semester else 'Unassigned semester'

    @property
    def academic_level_label(self):
        session_label = self.session.name if self.session else 'Unassigned session'
        return f"{session_label} - {self.semester_label}"

    def __str__(self):
        session_label = self.session.name if self.session else 'Unassigned session'
        semester_label = self.semester.name if self.semester else 'Unassigned semester'
        return f"{self.course.code} in {self.program.code} ({session_label} / {semester_label})"

    

class SemesterRegistration(models.Model):
    STATUS_CHOICES = (
        ('NORMAL', 'Normal'),
        ('RETAKE', 'Retake'),
        ('PROBATION', 'Probation'),
        ('EXTRA_LOAD', 'Extra Load'),
    )

    student = models.ForeignKey('students.StudentProfile', on_delete=models.CASCADE, related_name='semester_registrations')
    session = models.ForeignKey(AcademicSession, on_delete=models.CASCADE, related_name='semester_registrations')
    semester = models.ForeignKey(Semester, on_delete=models.CASCADE, related_name='semester_registrations')
    student_class = models.ForeignKey(Class, on_delete=models.SET_NULL, null=True, blank=True, related_name='semester_registrations')
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default='NORMAL')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('student', 'semester')

    def clean(self):
        if self.semester_id and self.session_id and self.semester.session_id != self.session_id:
            raise ValidationError({'semester': 'Selected semester must belong to the selected academic session.'})

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.student} - {self.session} / {self.semester} ({self.status})"





