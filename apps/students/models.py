import os
import uuid
from django.db import models, transaction
from django.conf import settings
from django.utils import timezone
from django.core.validators import FileExtensionValidator

from .validators import (
    PHONE_REGEX,
    NATIONAL_ID_REGEX,
    COURSE_CODE_REGEX,
    INTAKE_MONTH_REGEX,
    validate_file_size_5mb,
    validate_image_file_2mb,
    validate_date_of_birth,
    validate_admission_date
)

document_validator = FileExtensionValidator(allowed_extensions=['pdf', 'doc', 'docx'])

def student_doc_path(instance, filename):
    ext = filename.split('.')[-1]
    filename = f"{uuid.uuid4().hex[:10]}.{ext}"
    identifier = instance.student_number or "temp"
    return os.path.join('students', identifier, 'documents', filename)


class RegistrationBatch(models.Model):
    BATCH_STATUS = [
        ('DRAFT', 'Draft / In Progress'),
        ('SUBMITTED', 'Submitted for Admin Approval'),
        ('PROCESSED', 'Processed by Admin'),
    ]

    batch_code = models.CharField(
        max_length=32, 
        unique=True, 
        blank=True,
        help_text="Auto-generated unique batch identification code (e.g., BATCH-2026-001)."
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_batches',
        help_text="The Registrar user account responsible for staging and submitting this batch."
    )
    status = models.CharField(
        max_length=16, 
        choices=BATCH_STATUS, 
        default='DRAFT',
        help_text="DRAFT = Active working session. SUBMITTED = Sent to Admin for approval."
    )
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

    # --- Account Link & Batch Reference ---
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='student_profile',
        help_text="Linked System User Account providing authentication credentials."
    )
    batch = models.ForeignKey(
        RegistrationBatch,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='students',
        help_text="Staging batch this student record belongs to during registration."
    )

    # --- Auto-Generated Identifiers ---
    student_number = models.CharField(
        max_length=15,
        unique=True,
        blank=True,
        help_text="System auto-generated identifier in format: YYYYMMXXXX (e.g., 2026080001)."
    )
    registration_number = models.CharField(
        max_length=64,
        unique=True,
        blank=True,
        help_text="System auto-generated institutional registration code (e.g., CSC/A/001/JAN/2026/)."
    )

    # --- Academic Setup ---
    course_code = models.CharField(
        max_length=16, 
        default="CSC", 
        validators=[COURSE_CODE_REGEX],
        help_text="Uppercase course abbreviation (e.g., CSC, BIT, BBA, DIT)."
    )
    intake_month = models.CharField(
        max_length=8, 
        default="JAN", 
        validators=[INTAKE_MONTH_REGEX],
        help_text="Three-letter intake month abbreviation (e.g., JAN, MAY, AUG)."
    )
    admission_date = models.DateField(
        default=timezone.now,
        validators=[validate_admission_date],
        help_text="Official date of enrollment/admission (Format: YYYY-MM-DD)."
    )
    current_stream = models.ForeignKey(
        'academics.ClassStream',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='students',
        help_text="Assigned class stream/section (e.g., Year 1 Stream A)."
    )

    # --- Photo & Bio Data ---
    passport_photo = models.ImageField(
        upload_to=student_doc_path, 
        null=True, 
        blank=True,
        validators=[validate_image_file_2mb],
        help_text="Upload official passport photo. Max size: 2MB. Formats: JPG, PNG."
    )
    date_of_birth = models.DateField(
        null=True, 
        blank=True,
        validators=[validate_date_of_birth],
        help_text="Student date of birth (Format: YYYY-MM-DD). Student must be at least 14 years old."
    )
    gender = models.CharField(
        max_length=16, 
        blank=True,
        help_text="Biological gender as listed on official documents (e.g., MALE, FEMALE)."
    )
    national_id = models.CharField(
        max_length=64, 
        blank=True, 
        null=True, 
        unique=True,
        validators=[NATIONAL_ID_REGEX],
        help_text="National Identification Number (NIN) or Passport Number (8-20 alphanumeric characters)."
    )
    phone_number = models.CharField(
        max_length=16, 
        blank=True, 
        validators=[PHONE_REGEX],
        help_text="Primary phone number (e.g., +256700000000 or 0700000000)."
    )

    # --- Academic Document Attachments ---
    ple_document = models.FileField(
        upload_to=student_doc_path,
        validators=[document_validator, validate_file_size_5mb],
        null=True,
        blank=True,
        help_text="Upload Primary Leaving Examination (PLE) Slip/Certificate. Max: 5MB (.pdf, .doc, .docx)."
    )
    uce_document = models.FileField(
        upload_to=student_doc_path,
        validators=[document_validator, validate_file_size_5mb],
        null=True,
        blank=True,
        help_text="Upload Uganda Certificate of Education (UCE) Result Slip/Certificate. Max: 5MB (.pdf, .doc, .docx)."
    )
    uace_document = models.FileField(
        upload_to=student_doc_path,
        validators=[document_validator, validate_file_size_5mb],
        null=True,
        blank=True,
        help_text="Upload Uganda Advanced Certificate of Education (UACE) Result Slip. Max: 5MB (.pdf, .doc, .docx)."
    )
    other_academic_documents = models.FileField(
        upload_to=student_doc_path,
        validators=[document_validator, validate_file_size_5mb],
        null=True,
        blank=True,
        help_text="Upload additional diploma transcripts or certificates. Max: 5MB (.pdf, .doc, .docx)."
    )

    # --- Guardian Info ---
    guardian_name = models.CharField(
        max_length=128, 
        blank=True,
        help_text="Full legal name of parent or legal guardian."
    )
    guardian_phone = models.CharField(
        max_length=32, 
        blank=True, 
        validators=[PHONE_REGEX],
        help_text="Primary phone number of parent or legal guardian."
    )
    guardian_email = models.EmailField(
        blank=True, 
        null=True,
        help_text="Contact email address of parent or legal guardian."
    )

    # --- Approval System Metadata ---
    approval_status = models.CharField(
        max_length=16, 
        choices=APPROVAL_STATUS, 
        default='DRAFT',
        help_text="Workflow status tracking progress from registration to approval."
    )
    approval_token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    rejection_reason = models.TextField(
        blank=True, 
        null=True,
        help_text="Reason provided by Administrator if registration is rejected."
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approved_students',
        help_text="Admin user account that processed and approved this registration."
    )
    approval_date = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.student_number or 'UNASSIGNED'} | {self.registration_number or 'PENDING'} - {self.user.get_full_name() or self.user.username}"

    def save(self, *args, **kwargs):
        now = timezone.now()
        year = self.admission_date.year if self.admission_date else now.year

        # Keep generation and the actual save inside the same transaction so locks held by
        # select_for_update() apply until the row is persisted. This avoids race conditions
        # where two concurrent requests compute the same candidate and both commit.
        with transaction.atomic():
            if not self.student_number:
                prefix = now.strftime("%Y%m")
                last_student = (
                    StudentProfile.objects
                    .select_for_update()
                    .filter(student_number__startswith=prefix)
                    .order_by('-student_number')
                    .first()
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

            if not self.registration_number:
                code = self.course_code.upper() if self.course_code else "CSC"
                month = self.intake_month.upper() if self.intake_month else "JAN"
                reg_prefix = f"{code}/A/"

                qs_reg = StudentProfile.objects.select_for_update().filter(
                    registration_number__startswith=reg_prefix,
                    admission_date__year=year
                )
                seq_reg = qs_reg.count() + 1
                # loop to avoid collisions (still under the same transaction lock)
                while True:
                    candidate = f"{code}/A/{seq_reg:03d}/{month}/{year}/"
                    if not StudentProfile.objects.filter(registration_number=candidate).exists():
                        self.registration_number = candidate
                        break
                    seq_reg += 1

            # Perform the actual save while we still hold the DB lock(s)
            super().save(*args, **kwargs)

class Enrollment(models.Model):
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name='enrollments')
    class_stream = models.ForeignKey('academics.ClassStream', on_delete=models.CASCADE, related_name='enrollments')
    enrollment_date = models.DateField(default=timezone.now)
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = ('student', 'class_stream')

    def __str__(self):
        return f"{self.student.student_number} enrolled in {self.class_stream.name}"