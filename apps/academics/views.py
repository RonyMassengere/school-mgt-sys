from django.db.models import Prefetch
from django.utils import timezone
from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import exceptions, filters, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import viewsets, permissions, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Prefetch
from django_filters.rest_framework import DjangoFilterBackend
from .models import CourseEnrollment, SemesterRegistration
from .serializers import CourseEnrollmentSerializer
from .models import (
    AcademicSession,
    Class,
    Course,
    CourseEnrollment,
    CurriculumUnit,
    Faculty,
    Program,
    Semester,
    SemesterRegistration,
)
from .permissions import IsAdminOrRegistrar
from apps.accounts.permissions import IsStudent
from .serializers import (
    AcademicSessionSerializer,
    ClassSerializer,
    CourseEnrollmentSerializer,
    CourseSerializer,
    CurriculumUnitSerializer,
    FacultySerializer,
    ProgramSerializer,
    SemesterRegistrationSerializer,
    SemesterSerializer,
)



class FacultyViewSet(viewsets.ModelViewSet):
    queryset = Faculty.objects.all()
    serializer_class = FacultySerializer
    permission_classes = [IsAuthenticated, IsAdminOrRegistrar]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name', 'code']


class ProgramViewSet(viewsets.ModelViewSet):
    queryset = Program.objects.select_related('faculty').all()
    serializer_class = ProgramSerializer
    permission_classes = [IsAuthenticated, IsAdminOrRegistrar]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name', 'code', 'faculty__name']


class AcademicSessionViewSet(viewsets.ModelViewSet):
    queryset = AcademicSession.objects.all()
    serializer_class = AcademicSessionSerializer
    permission_classes = [IsAuthenticated, IsAdminOrRegistrar]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name']


class SemesterViewSet(viewsets.ModelViewSet):
    queryset = Semester.objects.select_related('session').all()
    serializer_class = SemesterSerializer
    permission_classes = [IsAuthenticated, IsAdminOrRegistrar]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name', 'session__name']


class ClassViewSet(viewsets.ModelViewSet):
    queryset = Class.objects.select_related('program', 'session', 'semester').all()
    serializer_class = ClassSerializer
    permission_classes = [IsAuthenticated, IsAdminOrRegistrar]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name', 'code', 'program__name']

    @transaction.atomic
    def perform_create(self, serializer):
        kwargs = {}

        if not serializer.validated_data.get('session'):
            current_session = AcademicSession.objects.filter(is_current=True).first()
            if not current_session:
                raise exceptions.ValidationError({"session": "No active Academic Session found."})
            kwargs['session'] = current_session
        else:
            current_session = serializer.validated_data['session']

        if not serializer.validated_data.get('semester'):
            current_semester = Semester.objects.filter(session=current_session, is_current=True).first()
            if not current_semester:
                raise exceptions.ValidationError({"semester": "No active Semester found for this session."})
            kwargs['semester'] = current_semester

        serializer.save(**kwargs)


class CourseViewSet(viewsets.ModelViewSet):
    queryset = Course.objects.prefetch_related('curriculum_units').all()
    serializer_class = CourseSerializer
    permission_classes = [IsAuthenticated, IsAdminOrRegistrar]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['code', 'title']


class CurriculumUnitViewSet(viewsets.ModelViewSet):
    queryset = CurriculumUnit.objects.select_related('program', 'course').all()
    serializer_class = CurriculumUnitSerializer
    permission_classes = [IsAuthenticated, IsAdminOrRegistrar]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['course__code', 'program__name']


class SemesterRegistrationViewSet(viewsets.ModelViewSet):
    queryset = SemesterRegistration.objects.select_related('student', 'session', 'semester', 'student_class').all()
    serializer_class = SemesterRegistrationSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['student__user__username', 'student__student_number', 'semester__name']

    def perform_create(self, serializer):
        user = self.request.user
        if not (user.is_staff or user.is_superuser or getattr(user, 'role', '') in ['ADMIN', 'REGISTRAR']):
            raise permissions.PermissionDenied('Use the register-current action to register your semester.')
        serializer.save(session=serializer.validated_data['semester'].session)

    def perform_update(self, serializer):
        user = self.request.user
        if not (user.is_staff or user.is_superuser or getattr(user, 'role', '') in ['ADMIN', 'REGISTRAR']):
            raise permissions.PermissionDenied('Semester registrations can only be managed by an administrator or registrar.')
        serializer.save()

    def perform_destroy(self, instance):
        user = self.request.user
        if not (user.is_staff or user.is_superuser or getattr(user, 'role', '') in ['ADMIN', 'REGISTRAR']):
            raise permissions.PermissionDenied('Semester registrations can only be managed by an administrator or registrar.')
        instance.delete()

    def get_queryset(self):
        user = self.request.user
        if user.is_staff or user.is_superuser or getattr(user, 'role', '') in ['ADMIN', 'REGISTRAR']:
            return self.queryset
        profile = getattr(user, 'student_profile', None)
        return self.queryset.filter(student=profile) if profile else self.queryset.none()

    @action(detail=False, methods=['post'], url_path='register-current', permission_classes=[IsStudent])
    @transaction.atomic
    def register_current(self, request):
        profile = request.user.student_profile
        if profile.approval_status != 'APPROVED':
            return Response({'detail': 'Your student profile is not approved.'}, status=status.HTTP_403_FORBIDDEN)

        current_session = AcademicSession.objects.filter(is_current=True).first()
        semester = Semester.objects.filter(
            session=current_session,
            is_current=True,
        ).select_related('session').first()
        if not semester or not semester.is_registration_open:
            return Response({'detail': 'Current semester registration is not open.'}, status=status.HTTP_400_BAD_REQUEST)

        registration, created = SemesterRegistration.objects.get_or_create(
            student=profile,
            semester=semester,
            defaults={
                'student_class': profile.current_class,
                'session': semester.session,
            },
        )
        profile.current_semester = semester
        profile.save(update_fields=['current_semester'])
        return Response(
            self.get_serializer(registration).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )

    @action(detail=True, methods=['get'])
    def course_load(self, request, pk=None):
        """Return the semester registration with its course load."""
        reg = get_object_or_404(
            SemesterRegistration.objects.prefetch_related('course_enrollments__course'),
            pk=pk,
        )
        serializer = self.get_serializer(reg)
        return Response(serializer.data)


class CourseEnrollmentViewSet(viewsets.ModelViewSet):
    serializer_class = CourseEnrollmentSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    # Filtering & Searching
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['status', 'course', 'is_retake', 'semester_registration__semester']
    
    # FIXED: Replaced 'student__registration_number' with traversed relationship
    search_fields = [
        'semester_registration__student__registration_number',
        'semester_registration__student__student_number',
        'course__code',
        'course__title'
    ]
    ordering_fields = ['enrolled_at', 'course__code']
    ordering = ['-enrolled_at']

    @transaction.atomic
    def perform_create(self, serializer):
        serializer.save(approval_status='PENDING')

    @action(detail=True, methods=['post'], url_path='approve', permission_classes=[IsAdminOrRegistrar])
    @transaction.atomic
    def approve(self, request, pk=None):
        enrollment = self.get_object()
        enrollment.approval_status = 'APPROVED'
        enrollment.rejection_reason = ''
        enrollment.approved_by = request.user
        enrollment.approval_date = timezone.now()
        enrollment.save(update_fields=['approval_status', 'rejection_reason', 'approved_by', 'approval_date'])
        return Response(self.get_serializer(enrollment).data)

    @action(detail=True, methods=['post'], url_path='reject', permission_classes=[IsAdminOrRegistrar])
    @transaction.atomic
    def reject(self, request, pk=None):
        enrollment = self.get_object()
        enrollment.approval_status = 'REJECTED'
        enrollment.rejection_reason = request.data.get('reason', '').strip()
        enrollment.approved_by = request.user
        enrollment.approval_date = timezone.now()
        enrollment.save(update_fields=['approval_status', 'rejection_reason', 'approved_by', 'approval_date'])
        return Response(self.get_serializer(enrollment).data)

    def get_queryset(self):
        user = self.request.user

        # Optimize database lookups using select_related across FK relationships
        base_qs = CourseEnrollment.objects.select_related(
            'course',
            'semester_registration',
            'semester_registration__student',
            'semester_registration__student__user',
            'semester_registration__semester',
            'semester_registration__student_class',
        )

        # Administrators, Staff, and Registrars see all records
        if user.is_staff or user.is_superuser or getattr(user, 'role', '') in ['ADMIN', 'REGISTRAR']:
            return base_qs.all()

        # Regular Students see only their own enrollments
        if hasattr(user, 'student_profile'):
            return base_qs.filter(semester_registration__student=user.student_profile)

        return CourseEnrollment.objects.none()

    @action(detail=False, methods=['post'], url_path='bulk-enroll')
    def bulk_enroll(self, request):
        """
        Custom endpoint allowing students to enroll in multiple courses in a single request.
        Payload: { "course_ids": [1, 2, 3] }
        """
        course_ids = request.data.get('course_ids', [])
        if not isinstance(course_ids, list) or not course_ids:
            return Response(
                {'detail': 'Please supply a non-empty array of course_ids.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if len(course_ids) != len(set(course_ids)):
            return Response(
                {'detail': 'course_ids must not contain duplicates.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializers_to_save = [
            self.get_serializer(data={'course': course_id})
            for course_id in course_ids
        ]
        errors = []
        for course_id, enrollment_serializer in zip(course_ids, serializers_to_save):
            if not enrollment_serializer.is_valid():
                errors.append({'course_id': course_id, 'errors': enrollment_serializer.errors})

        if errors:
            return Response(
                {'detail': 'No enrollments were saved because validation failed.', 'errors': errors},
                status=status.HTTP_400_BAD_REQUEST,
            )

        with transaction.atomic():
            enrollments = [
                enrollment_serializer.save(approval_status='PENDING')
                for enrollment_serializer in serializers_to_save
            ]

        return Response(
            {'enrolled': self.get_serializer(enrollments, many=True).data, 'errors': []},
            status=status.HTTP_201_CREATED,
        )

    @action(detail=False, methods=['get'], url_path='class-roster')
    def class_roster(self, request):
        """
        Returns full student roster and course enrollments for a given class & semester.
        Required query parameters: class_id, semester_id
        """
        class_id = request.query_params.get('class_id')
        semester_id = request.query_params.get('semester_id')

        if not class_id or not semester_id:
            return Response(
                {'detail': 'Both class_id and semester_id query parameters are required.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        regs = SemesterRegistration.objects.filter(
            student_class_id=class_id,
            semester_id=semester_id
        ).select_related(
            'student__user', 'session', 'semester'
        ).prefetch_related(
            Prefetch(
                'course_enrollments',
                queryset=CourseEnrollment.objects.select_related('course')
            )
        )

        roster_data = [
            {
                'student_id': r.student_id,
                'student_name': r.student.user.get_full_name(),
                'student_number': r.student.student_number,
                'registration_number': r.student.registration_number,
                'session_id': r.session_id,
                'session_name': r.session.name,
                'status': r.status,
                'courses': [
                    {
                        'id': e.id,
                        'code': e.course.code,
                        'title': e.course.title,
                        'status': e.status,
                        'is_retake': e.is_retake
                    }
                    for e in r.course_enrollments.all()
                ],
            }
            for r in regs
        ]

        return Response({
            'class_id': class_id,
            'semester_id': semester_id,
            'count': len(roster_data),
            'roster': roster_data
        })
    






















