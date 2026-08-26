import os
import uuid
from django.db import models, transaction
from django.conf import settings
from django.utils import timezone
from django.core.validators import FileExtensionValidator

from .validators import (
    PHONE_REGEX,
    NATIONAL_ID_REGEX,
    validate_file_size_5mb,
    validate_image_file_2mb,
    validate_date_of_birth,
    validate_admission_date
)

document_validator = FileExtensionValidator(allowed_extensions=['pdf', 'doc', 'docx'])


def student_doc_path(instance, filename):
    """Upload path for student documents.

    Use `student_number` when present. If not yet assigned (first save), fall
    back to a stable per-user folder (username or user id) so first-time file
    uploads don't end up in a generic "temp" folder that is never moved.
    """
    ext = filename.split('.')[-1]
    filename = f"{uuid.uuid4().hex[:10]}.{ext}"
    # Prefer the assigned student_number. If not present, fall back to the
    # user's username or id (user is created before StudentProfile in our flow).
    if getattr(instance, 'student_number', None):
        identifier = instance.student_number
    else:
        try:
            identifier = instance.user.username or f"user_{instance.user.pk}"
        except Exception:
            identifier = "temp"
    return os.path.join('students', identifier, 'documents', filename)


class RegistrationBatch(models.Model):
    BATCH_STATUS = [
        ('DRAFT', 'Draft / In Progress'),
        ('SUBMITTED', 'Submitted for Admin Approval'),
        ('PROCESSED', 'Processed by Admin'),
    ]

    batch_code = models.CharField(max_length=32, unique=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
        related_name='created_batches'
    )
    status = models.CharField(max_length=16, choices=BATCH_STATUS, default='DRAFT')
    created_at = models.DateTimeField(auto_now_add=True)
    submitted_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.batch_code} ({self.status}) - {self.students.count()} Students"

    def save(self, *args, **kwargs):
        if not self.batch_code:
            year = timezone.now().year
            seq = RegistrationBatch.objects.filter(created_at__year=year).count() + 1
            self.batch_code = f"BATCH-{year}-{seq:03d}"
        super().save(*args, **kwargs)


class StudentProfile(models.Model):
    APPROVAL_STATUS = [
        ('DRAFT', 'Draft (Not Submitted)'),
        ('PENDING', 'Pending Admin Approval'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='student_profile'
    )
    batch = models.ForeignKey(
        RegistrationBatch, on_delete=models.SET_NULL, null=True, blank=True, related_name='students'
    )

    student_number = models.CharField(max_length=15, unique=True, blank=True)
    registration_number = models.CharField(max_length=64, unique=True, blank=True)

    program = models.ForeignKey('academics.Program', on_delete=models.PROTECT, related_name='students', null=True)
    current_class = models.ForeignKey(
        'academics.Class', on_delete=models.SET_NULL, null=True, blank=True, related_name='students'
    )
    admission_session = models.ForeignKey(
        'academics.AcademicSession', on_delete=models.PROTECT, related_name='admitted_students',
        null=True, blank=True
    )

    # admission_date is a DateField representing the student's admission date.
    admission_date = models.DateField(null=True, blank=True, validators=[validate_admission_date])

    # current_semester is explicitly separate from admission_date
    current_semester = models.ForeignKey(
        'academics.Semester', on_delete=models.SET_NULL, null=True, blank=True, related_name='students'
    )

    passport_photo = models.ImageField(upload_to=student_doc_path, null=True, blank=True, validators=[validate_image_file_2mb])
    date_of_birth = models.DateField(null=True, blank=True, validators=[validate_date_of_birth])
    gender = models.CharField(max_length=16, blank=True)
    national_id = models.CharField(max_length=64, blank=True, null=True, unique=True, validators=[NATIONAL_ID_REGEX])
    phone_number = models.CharField(max_length=16, blank=True, validators=[PHONE_REGEX])

    ple_document = models.FileField(upload_to=student_doc_path, validators=[document_validator, validate_file_size_5mb], null=True, blank=True)
    uce_document = models.FileField(upload_to=student_doc_path, validators=[document_validator, validate_file_size_5mb], null=True, blank=True)
    uace_document = models.FileField(upload_to=student_doc_path, validators=[document_validator, validate_file_size_5mb], null=True, blank=True)
    other_academic_documents = models.FileField(upload_to=student_doc_path, validators=[document_validator, validate_file_size_5mb], null=True, blank=True)

    guardian_name = models.CharField(max_length=128, blank=True)
    guardian_phone = models.CharField(max_length=32, blank=True, validators=[PHONE_REGEX])
    guardian_email = models.EmailField(blank=True, null=True)

    approval_status = models.CharField(max_length=16, choices=APPROVAL_STATUS, default='DRAFT')
    approval_token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    rejection_reason = models.TextField(blank=True, null=True)
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_students')
    approval_date = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.student_number or 'UNASSIGNED'} | {self.registration_number or 'PENDING'} - {self.user.get_full_name() or self.user.username}"

    def save(self, *args, **kwargs):
        now = timezone.now()
        year = self.admission_date.year if self.admission_date else now.year

        with transaction.atomic():
            # generate student_number if missing
            if not self.student_number:
                prefix = now.strftime("%Y%m")
                last_student = (
                    StudentProfile.objects.select_for_update().filter(student_number__startswith=prefix).order_by('-student_number').first()
                )
                if last_student and last_student.student_number:
                    seq_str = last_student.student_number[len(prefix):]
                    try:
                        seq = int(seq_str) + 1
                    except ValueError:
                        seq = 1
                else:
                    seq = 1
                self.student_number = f"{prefix}{seq:04d}"

            # generate registration_number if missing; use program code and admission_session
            if not self.registration_number:
                code = (self.program.code if self.program and getattr(self.program, 'code', None) else "CSC").upper()
                if self.admission_session and getattr(self.admission_session, 'start_date', None):
                    month = self.admission_session.start_date.strftime('%b').upper()
                else:
                    month = 'JAN'

                reg_prefix = f"{code}/A/"

                seq_reg = (
                    StudentProfile.objects.select_for_update()
                    .filter(registration_number__startswith=reg_prefix, admission_date__year=year)
                    .count()
                ) + 1

                while True:
                    random_suffix = uuid.uuid4().hex[:4].upper()
                    candidate_reg = f"{code}/A/{seq_reg:03d}/{month}/{year}/{random_suffix}"
                    if not StudentProfile.objects.filter(registration_number=candidate_reg).exists():
                        self.registration_number = candidate_reg
                        break
                    seq_reg += 1

            super().save(*args, **kwargs)
