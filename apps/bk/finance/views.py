from rest_framework import generics, status
from rest_framework.response import Response
from .serializers import (
    FeeStructureSerializer, FeeInvoiceSerializer, PaymentTransactionSerializer, BulkInvoiceGenerateSerializer
)
from .models import FeeStructure, FeeInvoice, PaymentTransaction
from apps.students.permissions import IsRegistrarOrAdmin
from apps.accounts.permissions import IsBursar
from rest_framework.permissions import IsAuthenticated
from django.db import transaction


class FeeStructureListCreateView(generics.ListCreateAPIView):
    queryset = FeeStructure.objects.select_related('class_level', 'term').all()
    serializer_class = FeeStructureSerializer
    permission_classes = [IsAuthenticated, IsBursar]


class BulkInvoiceGenerateView(generics.CreateAPIView):
    serializer_class = BulkInvoiceGenerateSerializer
    permission_classes = [IsAuthenticated, IsBursar]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            invoices = serializer.save()
        out = FeeInvoiceSerializer(invoices, many=True).data
        return Response(out, status=status.HTTP_201_CREATED)


class PaymentCreateView(generics.CreateAPIView):
    serializer_class = PaymentTransactionSerializer
    permission_classes = [IsAuthenticated, IsBursar]

    def perform_create(self, serializer):
        # recorded_by will default to request.user in serializer
        serializer.save()


class StudentInvoicesView(generics.ListAPIView):
    serializer_class = FeeInvoiceSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        student_id = self.kwargs.get('student_id')
        if user.is_superuser or user.role in ['ADMIN', 'BURSAR', 'REGISTRAR']:
            return FeeInvoice.objects.filter(student_id=student_id).select_related('term', 'student')
        # student self
        if user.role == 'STUDENT' and getattr(user, 'student_profile', None) and user.student_profile.id == int(student_id):
            return FeeInvoice.objects.filter(student_id=student_id).select_related('term', 'student')
        return FeeInvoice.objects.none()
