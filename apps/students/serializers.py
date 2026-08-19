from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils.html import escape

from apps.accounts.serializers import UserSerializer
from apps.academics.models import ClassStream
from .models import StudentProfile, RegistrationBatch
from .validators import (
    NAME_REGEX,
    PHONE_REGEX,
    NATIONAL_ID_REGEX,
    COURSE_CODE_REGEX,
    INTAKE_MONTH_REGEX,
    validate_file_size_5mb,
    validate_image_file_2mb,
    validate_date_of_birth,
    validate_admission_date
)

User = get_user_model()


class StudentUserCreateSerializer(serializers.ModelSerializer):
    """
    Nested serializer capturing student account credentials created by Registrar.
    Performs field sanitization, structure validation, and uniqueness checks.
    """
    first_name = serializers.CharField(
        max_length=150,
        required=True,
        validators=[NAME_REGEX],
        help_text="Student's official first name (e.g., Ronald)."
    )
    last_name = serializers.CharField(
        max_length=150,
        required=True,
        validators=[NAME_REGEX],
        help_text="Student's official last/family name (e.g., Nsamba)."
    )
    email = serializers.EmailField(
        required=True,
        help_text="Valid and unique contact email address (e.g., student@example.com)."
    )
    username = serializers.CharField(
        required=False,
        max_length=150,
        help_text="Optional unique username. Auto-generated from email prefix if omitted."
    )

    class Meta:
        model = User
        fields = ['username', 'email', 'first_name', 'last_name', 'password']
        extra_kwargs = {
            'password': {
                'write_only': True,
                'required': False,
                'help_text': 'Optional initial password. Auto-generated if left blank.'
            }
        }

    def validate_first_name(self, value):
        return escape(value.strip().title())

    def validate_last_name(self, value):
        return escape(value.strip().title())

    def validate_email(self, value):
        normalized_email = value.strip().lower()
        if User.objects.filter(email=normalized_email).exists():
            raise serializers.ValidationError("An account with this email address already exists.")
        return normalized_email

    def validate_username(self, value):
        if value:
            clean_username = value.strip().lower()
            if User.objects.filter(username=clean_username).exists():
                raise serializers.ValidationError("This username is already taken.")
            return clean_username
        return value


class RegistrarStudentCreateSerializer(serializers.ModelSerializer):
    """
    Primary intake serializer for Registrars to post single/multiple students into a Draft Batch.
    Includes validation for inputs, document uploads, and academic relationships.
    """
    user = StudentUserCreateSerializer()
    
    course_code = serializers.CharField(
        max_length=16,
        default="CSC",
        validators=[COURSE_CODE_REGEX],
        help_text="Course abbreviation in uppercase (e.g., CSC, BIT, BBA)."
    )
    intake_month = serializers.CharField(
        max_length=8,
        default="JAN",
        validators=[INTAKE_MONTH_REGEX],
        help_text="Three-letter intake code (JAN, FEB, MAR, APR, MAY, JUN, JUL, AUG, SEP, OCT, NOV, DEC)."
    )
    admission_date = serializers.DateField(
        validators=[validate_admission_date],
        help_text="Format: YYYY-MM-DD. Date when student is admitted."
    )
    date_of_birth = serializers.DateField(
        required=True,
        validators=[validate_date_of_birth],
        help_text="Format: YYYY-MM-DD. Student must be at least 14 years old."
    )
    gender = serializers.ChoiceField(
        choices=[('MALE', 'Male'), ('FEMALE', 'Female')],
        required=True,
        help_text="Select biological gender: MALE or FEMALE."
    )
    national_id = serializers.CharField(
        required=False,
        allow_blank=True,
        allow_null=True,
        validators=[NATIONAL_ID_REGEX],
        help_text="National Identification Number (NIN) or Passport Number (8-20 uppercase alphanumeric)."
    )
    phone_number = serializers.CharField(
        required=False,
        allow_blank=True,
        validators=[PHONE_REGEX],
        help_text="Primary phone number (e.g., +256700000000)."
    )
    guardian_phone = serializers.CharField(
        required=False,
        allow_blank=True,
        validators=[PHONE_REGEX],
        help_text="Guardian contact phone number."
    )
    guardian_name = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=128,
        help_text="Full name of parent or legal guardian."
    )

    # --- Document Upload Fields with File Validators ---
    passport_photo = serializers.ImageField(
        required=False,
        validators=[validate_image_file_2mb],
        help_text="Passport photo (.jpg, .jpeg, .png). Max size: 2MB."
    )
    ple_document = serializers.FileField(
        required=False,
        validators=[validate_file_size_5mb],
        help_text="PLE certificate/slip (.pdf, .doc, .docx). Max size: 5MB."
    )
    uce_document = serializers.FileField(
        required=False,
        validators=[validate_file_size_5mb],
        help_text="UCE result slip/certificate (.pdf, .doc, .docx). Max size: 5MB."
    )
    uace_document = serializers.FileField(
        required=False,
        validators=[validate_file_size_5mb],
        help_text="UACE result slip (.pdf, .doc, .docx). Max size: 5MB."
    )
    other_academic_documents = serializers.FileField(
        required=False,
        validators=[validate_file_size_5mb],
        help_text="Other certificates or transcripts (.pdf, .doc, .docx). Max size: 5MB."
    )

    class Meta:
        model = StudentProfile
        fields = [
            'user',
            'course_code',
            'intake_month',
            'admission_date',
            'current_stream',
            'passport_photo',
            'date_of_birth',
            'gender',
            'national_id',
            'phone_number',
            'ple_document',
            'uce_document',
            'uace_document',
            'other_academic_documents',
            'guardian_name',
            'guardian_phone',
            'guardian_email',
        ]

    # --- Field Level Validation ---
    def validate_course_code(self, value):
        return value.strip().upper()

    def validate_intake_month(self, value):
        return value.strip().upper()

    def validate_national_id(self, value):
        if value:
            clean_nin = value.strip().upper()
            if StudentProfile.objects.filter(national_id=clean_nin).exists():
                raise serializers.ValidationError("A student with this National ID / NIN already exists.")
            return clean_nin
        return value

    def validate_guardian_name(self, value):
        if value:
            return escape(value.strip().title())
        return value

    def validate_current_stream(self, value):
        """Ensures the selected ClassStream exists and is active."""
        if value and hasattr(value, 'is_active') and not value.is_active:
            raise serializers.ValidationError("Selected class stream is inactive and cannot accept new students.")
        return value

    # --- Object-Level Cross-Field Validation ---
    def validate(self, attrs):
        """Cross-checks fields to guarantee document completeness and guardian contact consistency."""
        guardian_name = attrs.get('guardian_name')
        guardian_phone = attrs.get('guardian_phone')
        guardian_email = attrs.get('guardian_email')

        # Guardian verification logic
        if guardian_name and not (guardian_phone or guardian_email):
            raise serializers.ValidationError({
                "guardian_phone": "Please provide at least a phone number or email for the guardian."
            })

        # Academic document requirement
        ple = attrs.get('ple_document')
        uce = attrs.get('uce_document')
        uace = attrs.get('uace_document')
        other = attrs.get('other_academic_documents')

        if not any([ple, uce, uace, other]):
            raise serializers.ValidationError({
                "academic_documents": "At least one academic document (PLE, UCE, UACE, or Other) must be attached."
            })

        return attrs

    # --- Atomic Creation ---
    @transaction.atomic
    def create(self, validated_data):
        request = self.context.get('request')
        registrar = request.user if request else None

        # Acquire (or create) active staging DRAFT batch for this Registrar using a DB lock
        # This reduces the race where multiple concurrent requests create duplicate DRAFT rows
        batch = (
            RegistrationBatch.objects.select_for_update()
            .filter(created_by=registrar, status='DRAFT')
            .first()
        )
        if not batch:
            batch = RegistrationBatch.objects.create(created_by=registrar, status='DRAFT')

        user_data = validated_data.pop('user')
        email = user_data['email']
        username = user_data.get('username') or email.split('@')[0]
        password = user_data.get('password') or User.objects.make_random_password()

        # Create user account via standard helper; keep creation minimal and explicit
        user_kwargs = {
            'username': username,
            'email': email,
            'first_name': user_data.get('first_name', ''),
            'last_name': user_data.get('last_name', ''),
            'password': password,
        }
        user = User.objects.create_user(**user_kwargs)

        # Create student profile attached to staging batch
        student_profile = StudentProfile.objects.create(
            user=user,
            batch=batch,
            approval_status='DRAFT',
            **validated_data
        )

        return student_profile


class StudentProfileSerializer(serializers.ModelSerializer):
    """
    Detailed read-only and management serializer for viewing completed student records.
    Uses the existing account UserSerializer.
    """
    user = UserSerializer(read_only=True)
    batch_code = serializers.CharField(source='batch.batch_code', read_only=True)
    stream_name = serializers.CharField(source='current_stream.name', read_only=True)

    class Meta:
        model = StudentProfile
        fields = [
            'id',
            'user',
            'batch',
            'batch_code',
            'student_number',
            'registration_number',
            'course_code',
            'intake_month',
            'admission_date',
            'current_stream',
            'stream_name',
            'passport_photo',
            'date_of_birth',
            'gender',
            'national_id',
            'phone_number',
            'ple_document',
            'uce_document',
            'uace_document',
            'other_academic_documents',
            'guardian_name',
            'guardian_phone',
            'guardian_email',
            'approval_status',
            'rejection_reason',
            'approval_date',
        ]
        read_only_fields = [
            'id',
            'student_number',
            'registration_number',
            'approval_status',
            'rejection_reason',
            'approval_date',
        ]


class SubmitBatchSerializer(serializers.Serializer):
    """Empty serializer for submit-batch action (no request body required)."""
    pass
