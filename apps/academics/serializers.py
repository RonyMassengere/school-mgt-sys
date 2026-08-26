from django.utils import timezone
from rest_framework import serializers
from rest_framework.validators import UniqueTogetherValidator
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
from django.contrib.auth import get_user_model
from apps.students.models import StudentProfile

User = get_user_model()


class CurriculumUnitSerializer(serializers.ModelSerializer):
    program = serializers.PrimaryKeyRelatedField(queryset=Program.objects.all())
    program_name = serializers.ReadOnlyField(source='program.name')
    program_code = serializers.ReadOnlyField(source='program.code')
    course = serializers.PrimaryKeyRelatedField(queryset=Course.objects.all())
    course_code = serializers.ReadOnlyField(source='course.code')
    course_title = serializers.ReadOnlyField(source='course.title')
    credit_hours = serializers.ReadOnlyField(source='course.credit_hours')
    session = serializers.PrimaryKeyRelatedField(queryset=AcademicSession.objects.all(), required=False, allow_null=True)
    session_name = serializers.ReadOnlyField(source='session.name')
    semester = serializers.PrimaryKeyRelatedField(queryset=Semester.objects.all(), required=False, allow_null=True)
    semester_name = serializers.ReadOnlyField(source='semester.name')
    semester_label = serializers.ReadOnlyField()
    academic_level_label = serializers.ReadOnlyField()

    class Meta:
        model = CurriculumUnit
        fields = [
            'id',
            'program',
            'program_name',
            'program_code',
            'course',
            'course_code',
            'course_title',
            'credit_hours',
            'session',
            'session_name',
            'semester',
            'semester_name',
            'semester_label',
            'academic_level_label',
        ]

    def validate(self, attrs):
        session = attrs.get('session', getattr(self.instance, 'session', None))
        semester = attrs.get('semester', getattr(self.instance, 'semester', None))

        if semester and session and semester.session_id != session.id:
            raise serializers.ValidationError({
                'semester': 'Selected semester must belong to the selected academic session.'
            })

        return attrs


class SemesterRegistrationSerializer(serializers.ModelSerializer):
    student = serializers.PrimaryKeyRelatedField(queryset=StudentProfile.objects.all())
    session = serializers.PrimaryKeyRelatedField(queryset=AcademicSession.objects.all(), required=False)
    semester = serializers.PrimaryKeyRelatedField(queryset=Semester.objects.all())
    student_name = serializers.ReadOnlyField(source='student.user.get_full_name')
    session_name = serializers.ReadOnlyField(source='session.name')
    semester_name = serializers.ReadOnlyField(source='semester.name')
    class Meta:
        model = SemesterRegistration
        fields = ['id', 'student', 'student_name', 'session', 'session_name', 'semester', 'semester_name', 'student_class', 'status', 'created_at']
        read_only_fields = ['id', 'student_name', 'semester_name', 'created_at']

    def validate(self, attrs):
        session = attrs.get('session', getattr(self.instance, 'session', None))
        semester = attrs.get('semester', getattr(self.instance, 'semester', None))
        if semester and not session:
            session = semester.session
            attrs['session'] = session
        if session and semester and semester.session_id != session.id:
            raise serializers.ValidationError({
                'semester': 'Selected semester must belong to the selected academic session.'
            })
        return attrs


class FacultySerializer(serializers.ModelSerializer):
    class Meta:
        model = Faculty
        fields = ['id', 'name', 'code']

    def validate_code(self, value):
        code = value.strip().upper()
        if not code.isalnum():
            raise serializers.ValidationError("Faculty code must be alphanumeric with no spaces.")
        return code

    def validate_name(self, value):
        return value.strip()


class ProgramSerializer(serializers.ModelSerializer):
    faculty_name = serializers.ReadOnlyField(source='faculty.name')

    class Meta:
        model = Program
        fields = ['id', 'faculty', 'faculty_name', 'name', 'code', 'duration_years']

    def validate_code(self, value):
        code = value.strip().upper()
        if not code.isalnum():
            raise serializers.ValidationError("Program code must be alphanumeric.")
        return code

    def validate_duration_years(self, value):
        if value < 1 or value > 10:
            raise serializers.ValidationError("Duration years must be between 1 and 10.")
        return value


class AcademicSessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = AcademicSession
        fields = ['id', 'name', 'start_date', 'end_date', 'is_current']

    def validate_name(self, value):
        name = value.strip()
        if not name:
            raise serializers.ValidationError("Academic session name cannot be empty.")
        return name

    def validate(self, attrs):
        start_date = attrs.get('start_date') or getattr(self.instance, 'start_date', None)
        end_date = attrs.get('end_date') or getattr(self.instance, 'end_date', None)

        if start_date and end_date and start_date >= end_date:
            raise serializers.ValidationError({
                "end_date": "Session end date must be strictly after the start date."
            })
        return attrs


class SemesterSerializer(serializers.ModelSerializer):
    session_name = serializers.ReadOnlyField(source='session.name')
    is_registration_open = serializers.ReadOnlyField()

    class Meta:
        model = Semester
        fields = [
            'id', 'session', 'session_name', 'name',
            'start_date', 'end_date', 'registration_deadline',
            'is_current', 'is_closed', 'is_registration_open'
        ]
        validators = [
            UniqueTogetherValidator(
                queryset=Semester.objects.all(),
                fields=['session', 'name'],
                message="A semester with this name already exists for the selected academic session."
            )
        ]

    def validate(self, attrs):
        session = attrs.get('session') or getattr(self.instance, 'session', None)
        start_date = attrs.get('start_date') or getattr(self.instance, 'start_date', None)
        end_date = attrs.get('end_date') or getattr(self.instance, 'end_date', None)
        reg_deadline = attrs.get('registration_deadline') or getattr(self.instance, 'registration_deadline', None)

        # 1. Date logic
        if start_date and end_date and start_date >= end_date:
            raise serializers.ValidationError({
                "end_date": "Semester end date must be strictly after the start date."
            })

        # 2. Registration deadline boundaries
        if reg_deadline and reg_deadline.date() < start_date:
            raise serializers.ValidationError({
                "registration_deadline": "Registration deadline cannot be before the semester start date."
            })

        # 3. Ensure semester dates fit inside its parent AcademicSession
        if session and start_date and end_date:
            if start_date < session.start_date or end_date > session.end_date:
                raise serializers.ValidationError({
                    "non_field_errors": [
                        f"Semester dates ({start_date} to {end_date}) must fall within the Academic Session "
                        f"range ({session.start_date} to {session.end_date})."
                    ]
                })

        return attrs


class ClassSerializer(serializers.ModelSerializer):
    # 1. Explicitly define program as a writable relational field
    program = serializers.PrimaryKeyRelatedField(queryset=Program.objects.all())
    program_name = serializers.ReadOnlyField(source='program.name')

    session = serializers.PrimaryKeyRelatedField(
        queryset=AcademicSession.objects.all(),
        required=False,
        allow_null=True
    )
    semester = serializers.PrimaryKeyRelatedField(
        queryset=Semester.objects.all(),
        required=False,
        allow_null=True
    )

    class Meta:
        model = Class
        fields = [
            'id', 
            'program', 
            'program_name', 
            'session', 
            'semester', 
            'name', 
            'code'
        ]

class CourseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Course
        fields = ['id', 'code', 'title', 'description', 'credit_hours', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


from rest_framework import serializers
from rest_framework.validators import UniqueTogetherValidator
from django.utils import timezone
from .models import CourseEnrollment, SemesterRegistration
class CourseEnrollmentSerializer(serializers.ModelSerializer):
    # Display read-only values traversed through semester_registration
    student_name = serializers.ReadOnlyField(source='semester_registration.student.user.get_full_name')
    student_number = serializers.ReadOnlyField(source='semester_registration.student.student_number')
    registration_number = serializers.ReadOnlyField(source='semester_registration.student.registration_number')
    semester_name = serializers.ReadOnlyField(source='semester_registration.semester.name')
    
    course_code = serializers.ReadOnlyField(source='course.code')
    course_title = serializers.ReadOnlyField(source='course.title')

    class Meta:
        model = CourseEnrollment
        fields = [
            'id', 
            'semester_registration', 
            'student_name', 
            'student_number', 
            'registration_number',
            'semester_name', 
            'course', 
            'course_code', 
            'course_title', 
            'is_retake', 
            'grade', 
            'status', 
            'approval_status',
            'rejection_reason',
            'approved_by',
            'approval_date',
            'enrolled_at'
        ]
        read_only_fields = [
            'id', 'semester_registration', 'grade', 'approved_by',
            'approval_date', 'enrolled_at', 'approval_status',
            'rejection_reason'
        ]
        validators = [
            UniqueTogetherValidator(
                queryset=CourseEnrollment.objects.all(),
                fields=['semester_registration', 'course'],
                message="You are already enrolled in this course for this semester registration."
            )
        ]

    def validate(self, attrs):
        request = self.context.get('request')
        user = request.user if request else None

        # 1. Authentication Check
        if not user or not user.is_authenticated:
            raise serializers.ValidationError({"detail": "Authentication is required to perform enrollment."})

        # 2. Retrieve StudentProfile
        try:
            profile = user.student_profile
        except AttributeError:
            raise serializers.ValidationError({"detail": "No student profile associated with this account."})

        # 3. Verify Admin Approval Status
        if profile.approval_status != 'APPROVED':
            raise serializers.ValidationError({
                "detail": f"Enrollment locked. Your student profile status is '{profile.get_approval_status_display()}'."
            })

        # 4. Resolve Active Semester & SemesterRegistration
        semester_reg = attrs.get('semester_registration')
        if not semester_reg:
            semester = profile.current_semester
            if not semester:
                raise serializers.ValidationError({
                    "detail": "No current active semester assigned to your profile."
                })

            # Retrieve active, approved registration for this student and term
            semester_reg = SemesterRegistration.objects.filter(
                student=profile,
                semester=semester
            ).first()

            if not semester_reg:
                raise serializers.ValidationError({
                    "detail": "You do not have an active Semester Registration record for this term. Complete semester registration first."
                })

            attrs['semester_registration'] = semester_reg

        semester = semester_reg.semester

        # 5. Semester Deadline & Registration Open Checks
        status_choice = attrs.get('status', 'REGISTERED')
        if status_choice == 'REGISTERED':
            if hasattr(semester, 'is_registration_open') and not semester.is_registration_open:
                raise serializers.ValidationError({"semester": "Registration for this semester is closed."})

            if hasattr(semester, 'is_closed') and semester.is_closed:
                raise serializers.ValidationError({"semester": "Cannot enroll in courses for a closed semester."})

            if getattr(semester, 'registration_deadline', None) and timezone.now() > semester.registration_deadline:
                raise serializers.ValidationError({
                    "registration_deadline": "Course registration deadline for this semester has passed."
                })

        # 6. Check Course Eligibility (Curriculum alignment)
        course = attrs.get('course')
        if course and profile.program:
            is_eligible = CurriculumUnit.objects.filter(
                program_id=profile.program_id,
                course_id=course.id,
                session_id=semester_reg.session_id,
                semester_id=semester_reg.semester_id,
            ).exists()
            if not is_eligible:
                raise serializers.ValidationError({
                    "course": f"The course '{course.code}' is not mapped to your program ({profile.program.code}) in the curriculum."
                })

        return attrs