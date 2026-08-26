import json

from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils.html import escape

from apps.accounts.serializers import UserSerializer
from apps.academics.models import (
    Program,
    Class,
    AcademicSession,
    Semester,
    SemesterRegistration,
    CourseEnrollment,
    Course,
    CurriculumUnit,
)
from apps.academics.serializers import ProgramSerializer, ClassSerializer, AcademicSessionSerializer, CourseEnrollmentSerializer
from .models import StudentProfile, RegistrationBatch
from .validators import (
    NAME_REGEX,
    PHONE_REGEX,
    NATIONAL_ID_REGEX,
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
        help_text="Student's official first name."
    )
    last_name = serializers.CharField(
        max_length=150,
        required=True,
        validators=[NAME_REGEX],
        help_text="Student's official last/family name."
    )
    email = serializers.EmailField(
        required=True,
        help_text="Valid and unique contact email address."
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
    user = StudentUserCreateSerializer()

    program = serializers.PrimaryKeyRelatedField(
        queryset=Program.objects.all(),
        required=True,
        help_text="ID of the academic program (e.g., BSc Computer Science)."
    )
    admission_session = serializers.PrimaryKeyRelatedField(
        queryset=AcademicSession.objects.all(),
        required=False,
        allow_null=True,
        help_text="Academic session the student was admitted in (e.g., 2026/2027)."
    )

    current_class = serializers.PrimaryKeyRelatedField(
        queryset=Class.objects.all(),
        required=False,
        allow_null=True,
        help_text="ID of the assigned class/stream (e.g., CS-Y1A)."
    )

    admission_date = serializers.DateField(
        validators=[validate_admission_date],
        help_text="Format: YYYY-MM-DD. Date student was admitted."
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
        help_text="National Identification Number (NIN) or Passport Number."
    )
    phone_number = serializers.CharField(
        required=False,
        allow_blank=True,
        validators=[PHONE_REGEX],
        help_text="Primary contact phone number."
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

    # --- Document Upload Fields ---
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
            'program',
            'admission_session',
            'current_class',
            'admission_date',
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

    # --- Object-Level Cross-Field Validation ---
    def validate(self, attrs):
        program = attrs.get('program')
        current_class = attrs.get('current_class')

        # 1. Academic Structure Alignment
        if current_class and program:
            if current_class.program_id != program.id:
                raise serializers.ValidationError({
                    "current_class": f"The class '{current_class.name}' does not belong to the selected program '{program.name}'."
                })

        # 2. Guardian Contact Completeness
        guardian_name = attrs.get('guardian_name')
        guardian_phone = attrs.get('guardian_phone')
        guardian_email = attrs.get('guardian_email')

        if guardian_name and not (guardian_phone or guardian_email):
            raise serializers.ValidationError({
                "guardian_phone": "Please provide at least a phone number or email for the guardian."
            })

        # 3. Academic Document Attachment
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
    def create(self, validated_data):
        with transaction.atomic():
            return self._create_atomically(validated_data)

    def _create_atomically(self, validated_data):
        request = self.context.get('request')
        registrar = request.user if request else None

        # Get or create active staging DRAFT batch for this Registrar.
        # Use select_for_update() on any existing draft to avoid race conditions.
        with transaction.atomic():
            draft_qs = RegistrationBatch.objects.select_for_update().filter(created_by=registrar, status='DRAFT')
            active_batch = draft_qs.first()
            if not active_batch:
                active_batch = RegistrationBatch.objects.create(created_by=registrar, status='DRAFT')

        user_data = validated_data.pop('user')
        email = user_data['email']
        username = user_data.get('username') or email.split('@')[0]
        password = user_data.get('password') or User.objects.make_random_password()

        # Step 1: Create user account
        user = User.objects.create_user(
            username=username,
            email=email,
            first_name=user_data.get('first_name', ''),
            last_name=user_data.get('last_name', ''),
            password=password,
            role='STUDENT' if hasattr(User, 'role') else None,
            is_active=False,
            is_approved=False
        )

        # Step 2: Create student profile
        student_profile = StudentProfile.objects.create(
            user=user,
            batch=active_batch,
            approval_status='DRAFT',
            **validated_data
        )

        # Assign the current academic context to the profile only. Semester
        # registration happens after profile approval through register-current.
        current_session = AcademicSession.objects.filter(is_current=True).first()
        if not student_profile.admission_session:
            student_profile.admission_session = current_session
        student_profile.save(update_fields=['admission_session'])

        return student_profile
    


class StudentProfileSerializer(serializers.ModelSerializer):
    """
    Detailed read-only and management serializer for viewing completed student records.
    Exposes nested details for Program, Class, and AcademicSession.
    """
    user = UserSerializer(read_only=True)
    batch_code = serializers.CharField(source='batch.batch_code', read_only=True)

    program_details = ProgramSerializer(source='program', read_only=True)
    class_details = ClassSerializer(source='current_class', read_only=True)
    admission_session_details = AcademicSessionSerializer(source='admission_session', read_only=True)

    class Meta:
        model = StudentProfile
        fields = [
            'id',
            'user',
            'batch',
            'batch_code',
            'registration_number',
            'program',
            'program_details',
            'admission_session',
            'admission_session_details',
            'current_class',
            'class_details',
            'admission_date',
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
            'registration_number',
            'approval_status',
            'rejection_reason',
            'approval_date',
        ]


class SubmitBatchSerializer(serializers.Serializer):
    """Empty serializer for submit-batch action (no request body required)."""
    pass