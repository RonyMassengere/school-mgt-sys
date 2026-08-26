from rest_framework import generics, status
from rest_framework.response import Response
from django.db import transaction
from rest_framework.permissions import IsAuthenticated
from rest_framework import status, viewsets, permissions
from rest_framework.decorators import action
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from django.utils import timezone
from django.core.mail import send_mail
from django.conf import settings
from django.db import transaction
from .services import send_registrar_submission_admin_email
from apps.accounts.models import EmailVerificationToken  # Your token model
from apps.accounts.services import send_verification_email
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework.authentication import SessionAuthentication


# Import your custom role permissions
from apps.accounts.permissions import IsAdminUser, IsRegistrar

from .models import RegistrationBatch, StudentProfile
from .serializers import (
    RegistrarStudentCreateSerializer,
    StudentProfileSerializer,
    SubmitBatchSerializer
)


class RegistrarStudentViewSet(viewsets.ModelViewSet):
    # Base endpoint: /api/v1/students/registrar/
    # POST   /api/v1/students/registrar/       Create one or more students.
    # GET    /api/v1/students/registrar/       List registrar's draft students.
    # GET    /api/v1/students/registrar/<id>/ Retrieve one draft student.
    # PUT    /api/v1/students/registrar/<id>/ Update one draft student.
    # PATCH  /api/v1/students/registrar/<id>/ Partially update one draft student.
    # DELETE /api/v1/students/registrar/<id>/ Delete one draft student.
    permission_classes = [permissions.IsAuthenticated, IsRegistrar]
    authentication_classes = [JWTAuthentication]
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
        ).select_related('user', 'batch', 'current_class')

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
        Create a single student or an array of students in the registrar's
        active draft batch.
        """
        is_many = isinstance(request.data, list)

        # Pre-check for duplicate emails/usernames within a batch payload
        if is_many:
            emails = []
            usernames = []
            for item in request.data:
                user = item.get('user') or {}
                email = (user.get('email') or '').strip().lower()
                username = (user.get('username') or '').strip().lower()
                if email:
                    emails.append(email)
                if username:
                    usernames.append(username)

            dup_emails = {e for e in emails if emails.count(e) > 1}
            dup_usernames = {u for u in usernames if usernames.count(u) > 1}
            if dup_emails or dup_usernames:
                return Response({
                    'detail': 'Duplicate emails or usernames present in payload.',
                    'duplicate_emails': list(dup_emails),
                    'duplicate_usernames': list(dup_usernames)
                }, status=status.HTTP_400_BAD_REQUEST)

            # Also check against DB for existing emails/usernames to provide
            # a clear error before attempting creation.
            from django.contrib.auth import get_user_model
            User = get_user_model()
            existing_emails = set(User.objects.filter(email__in=emails).values_list('email', flat=True)) if emails else set()
            existing_usernames = set(User.objects.filter(username__in=usernames).values_list('username', flat=True)) if usernames else set()
            if existing_emails or existing_usernames:
                return Response({
                    'detail': 'Some emails or usernames in the payload already exist in the system.',
                    'existing_emails': list(existing_emails),
                    'existing_usernames': list(existing_usernames)
                }, status=status.HTTP_400_BAD_REQUEST)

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
        Submit the registrar's active draft batch for admin approval.
        """
        # Lock any draft batch row to avoid concurrent submit races.
        with transaction.atomic():
            batch = RegistrationBatch.objects.select_for_update().filter(created_by=request.user, status='DRAFT').first()
            if not batch:
                return Response({"error": "No active draft batch found to submit."}, status=status.HTTP_404_NOT_FOUND)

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


class AdminStudentViewSet(viewsets.ModelViewSet):
    """
    API endpoints restricted to administrators:
    - /api/v1/students/admin/                         List pending students.
    - /api/v1/students/admin/<id>/                    Retrieve/update/delete a student.
    - /api/v1/students/admin/pending-summary/         Show pending batch counts.
    - /api/v1/students/admin/batch/<batch_id>/students/ List a submitted batch's students.
    - /api/v1/students/admin/<id>/approve-student/    Approve one student.
    - /api/v1/students/admin/<id>/reject-student/     Reject one student.
    - /api/v1/students/admin/approve-batch/<batch_id>/ Approve an entire batch.
    """
    permission_classes = [permissions.IsAuthenticated, IsAdminUser]
    serializer_class = StudentProfileSerializer
    authentication_classes = [JWTAuthentication, SessionAuthentication]

    def get_queryset(self):
        """Returns all students across all submitted batches awaiting approval."""
        return StudentProfile.objects.filter(
            approval_status='PENDING'
        ).select_related('user', 'batch', 'current_class')

    def get_serializer_class(self):
        if self.action == 'create':
            return RegistrarStudentCreateSerializer
        return StudentProfileSerializer

    # --- 1. Dashboard Counter & Pending Batches Overview ---
    @action(detail=False, methods=['get'], url_path='pending-summary')
    def pending_summary(self, request):
        """GET /api/v1/students/admin/pending-summary/ - Pending batch summary."""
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

    #---- View Studnets in a specific batch ----
    @action(detail=False, methods=['get'], url_path='batch/(?P<batch_id>\d+)/students')
    def view_batch_students(self, request, batch_id=None):
        """GET /api/v1/students/admin/batch/<batch_id>/students/ - View batch students."""
        try:
            batch = RegistrationBatch.objects.get(pk=batch_id, status='SUBMITTED')
        except RegistrationBatch.DoesNotExist:
            return Response({"error": "Submitted batch not found."}, status=status.HTTP_404_NOT_FOUND)

        students = batch.students.filter(approval_status='PENDING')
        serializer = self.get_serializer(students, many=True)
        return Response({
            "batch_code": batch.batch_code,
            "total_pending_students": students.count(),
            "students": serializer.data
        }, status=status.HTTP_200_OK)
    

    # --- 2. Approve Single Student & Send Email ---
    @action(detail=True, methods=['post'], url_path='approve-student')
    def approve_student(self, request, pk=None):
        """POST /api/v1/students/admin/<id>/approve-student/ - Approve a student."""
        student = self.get_object()

        with transaction.atomic():
            student.approval_status = 'APPROVED'
            student.approved_by = request.user
            student.approval_date = timezone.now()
            student.rejection_reason = None
            student.save()

            #update user linked to aacount
            user = student.user
            user.is_approved = True
            

            # Update parent batch status if all students in batch are processed
            batch = student.batch
            if batch and not batch.students.filter(approval_status='PENDING').exists():
                batch.status = 'PROCESSED'
                batch.save()

            # Create token & dispatch verification email using accounts app service
            EmailVerificationToken.objects.filter(user=student.user).delete()
            token = EmailVerificationToken.objects.create(user=student.user)
        send_verification_email(user=student.user, token=token)

        return Response({
            "message": f"Student '{student.user.get_full_name()}' approved successfully and verification email sent.",
            "student_number": student.student_number,
            "approval_status": student.approval_status,
            "email": student.user.email
        }, status=status.HTTP_200_OK)

    # --- 3. Reject Single Student ---
    @action(detail=True, methods=['post'], url_path='reject-student')
    def reject_student(self, request, pk=None):
        """POST /api/v1/students/admin/<id>/reject-student/ - Reject a student."""
        student = self.get_object()
        reason = request.data.get('reason', 'Documents failed verification criteria.')

        student.approval_status = 'REJECTED'
        student.rejection_reason = reason
        student.approved_by = request.user
        student.approval_date = timezone.now()
        student.is_approved = False
        student.save()

        return Response({
            "message": f"Student '{student.user.get_full_name()}' registration rejected.",
            "rejection_reason": reason,
            "approval_status": student.approval_status
        }, status=status.HTTP_200_OK)

    # --- 4. Approve Entire Batch & Dispatch Emails in Bulk ---
    @action(detail=False, methods=['post'], url_path='approve-batch/(?P<batch_id>\d+)')
    def approve_batch(self, request, batch_id=None):
        """POST /api/v1/students/admin/approve-batch/<batch_id>/ - Approve a batch."""
        try:
            batch = RegistrationBatch.objects.get(pk=batch_id, status='SUBMITTED')
        except RegistrationBatch.DoesNotExist:
            return Response({"error": "Submitted batch not found."}, status=status.HTTP_404_NOT_FOUND)

        pending_students = batch.students.filter(approval_status='PENDING')
        updated_count = pending_students.count()

        if updated_count == 0:
            return Response({"error": "No pending students found in this batch."}, status=status.HTTP_400_BAD_REQUEST)

        with transaction.atomic():
            # Iterate through each student to assign tokens and spawn background emails
            for student in pending_students:
                student.approval_status = 'APPROVED'
                student.approved_by = request.user
                student.approval_date = timezone.now()
                student.is_approved = True
                student.save()

                # 2. Update User Account
                user = student.user
                user.is_approved = True
                user.save()

                # 3. Clean up old tokens first to prevent UNIQUE constraint failure
                EmailVerificationToken.objects.filter(user=user).delete()
                token = EmailVerificationToken.objects.create(user=user)

                # 4. Queue or send email
                send_verification_email(user=user, token=token)

                


            batch.status = 'PROCESSED'
            batch.save()

        return Response({
            "message": f"Successfully approved all {updated_count} student(s) in batch '{batch.batch_code}' and dispatched verification emails.",
            "batch_code": batch.batch_code,
            "total_approved": updated_count
        }, status=status.HTTP_200_OK)