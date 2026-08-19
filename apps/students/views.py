from rest_framework import generics, status
from rest_framework.response import Response
from django.db import transaction
from .models import StudentProfile, Enrollment
from rest_framework.permissions import IsAuthenticated
from rest_framework import status, viewsets, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from django.utils import timezone
from django.core.mail import send_mail
from django.conf import settings
from django.db import transaction
from .services import send_registrar_submission_admin_email

# Import your custom role permissions
from apps.accounts.permissions import IsAdminUser, IsRegistrar
from django.contrib.auth import get_user_model

from .models import RegistrationBatch, StudentProfile
from .serializers import (
    RegistrarStudentCreateSerializer,
    StudentProfileSerializer,
    SubmitBatchSerializer
)

User = get_user_model()


class RegistrarStudentViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated, IsRegistrar]
    parser_classes = [JSONParser, MultiPartParser, FormParser]
    queryset = StudentProfile.objects.all()
    serializer_class = StudentProfileSerializer
    
    def get_queryset(self):
        user = self.request.user
        if getattr(self, 'swagger_fake_view', False) or not user.is_authenticated:
            return StudentProfile.objects.none()

        return StudentProfile.objects.filter(
            batch__created_by=user,
            batch__status='DRAFT'
        ).select_related('user', 'batch', 'current_stream')

    def get_serializer_class(self):
        # Standard POST (create) uses the creation serializer
        if self.action == 'create':
            return RegistrarStudentCreateSerializer
        # Submit batch uses the empty serializer (no input fields required)
        if self.action == 'submit_batch':
            return SubmitBatchSerializer
        return StudentProfileSerializer

    def create(self, request, *args, **kwargs):
        """
        POST /api/v1/students/registrar/
        Supports single student JSON object OR an array [] of student objects.
        Performs an upfront duplicate-email check across the full payload when many are posted.
        """
        is_many = isinstance(request.data, list)

        # When bulk-posting, check for duplicate emails/usernames within the payload
        if is_many:
            emails = []
            for idx, item in enumerate(request.data):
                try:
                    email = item.get('user', {}).get('email')
                except Exception:
                    email = None
                if not email:
                    return Response({"error": f"Item at index {idx} is missing user.email."}, status=status.HTTP_400_BAD_REQUEST)
                normalized = email.strip().lower()
                if normalized in emails:
                    return Response({"error": f"Duplicate email '{normalized}' found in payload."}, status=status.HTTP_400_BAD_REQUEST)
                emails.append(normalized)

            # Check against existing users in DB
            existing = User.objects.filter(email__in=emails).values_list('email', flat=True)
            if existing:
                return Response({"error": f"The following emails already exist: {', '.join(existing)}"}, status=status.HTTP_400_BAD_REQUEST)

        serializer = self.get_serializer(
            data=request.data,
            many=is_many,
            context={'request': request}
        )
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)

        count = len(serializer.data) if is_many else 1
        return Response(
            {
                "message": f"Successfully registered {count} student(s) into active draft batch.",
                "data": serializer.data
            },
            status=status.HTTP_201_CREATED,
            headers=headers
        )

    @action(detail=False, methods=['post'], url_path='submit-batch')
    def submit_batch(self, request):
        """
        POST /api/v1/students/registrar/submit-batch/
        Submits active DRAFT batch to PENDING and notifies Admin via background email.
        """
        try:
            batch = RegistrationBatch.objects.get(
                created_by=request.user, 
                status='DRAFT'
            )
        except RegistrationBatch.DoesNotExist:
            return Response(
                {"error": "No active draft batch found to submit."}, 
                status=status.HTTP_404_NOT_FOUND
            )

        staged_students = batch.students.filter(approval_status='DRAFT')
        student_count = staged_students.count()

        if student_count == 0:
            return Response(
                {"error": "Cannot submit an empty batch. Add at least one student first."}, 
                status=status.HTTP_400_BAD_REQUEST
            )

        with transaction.atomic():
            batch.status = 'SUBMITTED'
            batch.submitted_at = timezone.now()
            batch.save()

            staged_students.update(approval_status='PENDING')

        send_registrar_submission_admin_email(batch=batch, registrar=request.user)

        return Response({
            "message": f"Batch '{batch.batch_code}' ({student_count} students) submitted to Admin.",
            "batch_code": batch.batch_code,
            "total_submitted": student_count
        }, status=status.HTTP_200_OK)

    
class AdminStudentReviewViewSet(viewsets.ReadOnlyModelViewSet):
    """
    API Endpoints restricted to Administrators:
    - View submitted batches awaiting approval
    - Review individual/batch student profiles and documents
    - Approve or reject registrations
    """
    # Restricted strictly to authenticated users with Admin role
    permission_classes = [permissions.IsAuthenticated, IsAdminUser]
    serializer_class = StudentProfileSerializer

    def get_queryset(self):
        """Returns all students across all submitted batches awaiting approval."""
        return StudentProfile.objects.filter(
            approval_status='PENDING'
        ).select_related('user', 'batch', 'current_stream')

    # --- 1. Dashboard Counter & Pending Batches Overview ---
    @action(detail=False, methods=['get'], url_path='pending-summary')
    def pending_summary(self, request):
        """GET /api/v1/students/admin/pending-summary/"""
        pending_batches = RegistrationBatch.objects.filter(status='SUBMITTED').prefetch_related('students')
        pending_students_count = StudentProfile.objects.filter(approval_status='PENDING').count()

        batch_list = []
        for batch in pending_batches:
            batch_list.append({
                "batch_id": batch.id,
                "batch_code": batch.batch_code,
                "created_by": batch.created_by.get_full_name() if batch.created_by else "Unknown",
                "submitted_at": batch.submitted_at,
                "student_count": batch.students.filter(approval_status='PENDING').count()
            })

        return Response({
            "total_pending_students": pending_students_count,
            "pending_batches_count": pending_batches.count(),
            "batches": batch_list
        }, status=status.HTTP_200_OK)

    # --- 2. Approve Single Student ---
    @action(detail=True, methods=['post'], url_path='approve-student')
    def approve_student(self, request, pk=None):
        """POST /api/v1/students/admin/<id>/approve-student/"""
        student = self.get_object()
        student.approval_status = 'APPROVED'
        student.approved_by = request.user
        student.approval_date = timezone.now()
        student.rejection_reason = None
        student.save()

        # Update parent batch status if all students in batch are processed
        batch = student.batch
        if batch and not batch.students.filter(approval_status='PENDING').exists():
            batch.status = 'PROCESSED'
            batch.save()

        return Response({
            "message": f"Student '{student.user.get_full_name()}' approved successfully.",
            "student_number": student.student_number,
            "approval_status": student.approval_status
        }, status=status.HTTP_200_OK)

    # --- 3. Reject Single Student ---
    @action(detail=True, methods=['post'], url_path='reject-student')
    def reject_student(self, request, pk=None):
        """POST /api/v1/students/admin/<id>/reject-student/"""
        student = self.get_object()
        reason = request.data.get('reason', 'Documents failed verification criteria.')

        student.approval_status = 'REJECTED'
        student.rejection_reason = reason
        student.approved_by = request.user
        student.approval_date = timezone.now()
        student.save()

        return Response({
            "message": f"Student '{student.user.get_full_name()}' registration rejected.",
            "rejection_reason": reason,
            "approval_status": student.approval_status
        }, status=status.HTTP_200_OK)

    # --- 4. Approve Entire Batch at Once ---
    @action(detail=False, methods=['post'], url_path='approve-batch/(?P<batch_id>\d+)')
    def approve_batch(self, request, batch_id=None):
        """POST /api/v1/students/admin/approve-batch/<batch_id>/"""
        try:
            batch = RegistrationBatch.objects.get(pk=batch_id, status='SUBMITTED')
        except RegistrationBatch.DoesNotExist:
            return Response({"error": "Submitted batch not found."}, status=status.HTTP_404_NOT_FOUND)

        pending_students = batch.students.filter(approval_status='PENDING')
        updated_count = pending_students.count()

        pending_students.update(
            approval_status='APPROVED',
            approved_by=request.user,
            approval_date=timezone.now()
        )

        batch.status = 'PROCESSED'
        batch.save()

        return Response({
            "message": f"Successfully approved all {updated_count} student(s) in batch '{batch.batch_code}'.",
            "batch_code": batch.batch_code
        }, status=status.HTTP_200_OK)
