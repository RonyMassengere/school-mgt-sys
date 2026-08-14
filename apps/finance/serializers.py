from rest_framework import serializers
from .models import FeeStructure, FeeInvoice, PaymentTransaction
from apps.students.models import StudentProfile
from django.apps import apps


class FeeStructureSerializer(serializers.ModelSerializer):
    class Meta:
        model = FeeStructure
        fields = ('id', 'class_level', 'term', 'category', 'amount')


class FeeInvoiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = FeeInvoice
        fields = ('id', 'student', 'term', 'total_amount', 'paid_amount', 'status', 'created_at')
        read_only_fields = ('paid_amount', 'status', 'created_at')


class PaymentTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = PaymentTransaction
        fields = ('id', 'invoice', 'amount_paid', 'payment_method', 'reference_number', 'recorded_by', 'timestamp')
        read_only_fields = ('recorded_by', 'timestamp')

    def create(self, validated_data):
        request = self.context.get('request')
        if request and request.user and not validated_data.get('recorded_by'):
            validated_data['recorded_by'] = request.user
        tx = super().create(validated_data)
        return tx


class BulkInvoiceGenerateSerializer(serializers.Serializer):
    term = serializers.PrimaryKeyRelatedField(queryset=apps.get_model('academics', 'Term').objects.all())

    def create(self, validated_data):
        Term = apps.get_model('academics', 'Term')
        FeeStructure = apps.get_model('finance', 'FeeStructure')
        FeeInvoice = apps.get_model('finance', 'FeeInvoice')
        StudentProfile = apps.get_model('students', 'StudentProfile')
        term = validated_data['term']
        invoices = []
        students = StudentProfile.objects.select_related('current_stream').all()
        for s in students:
            # sum fee structures for student's class level and given term
            if not s.current_stream:
                continue
            class_level = s.current_stream.class_level
            items = FeeStructure.objects.filter(class_level=class_level, term=term)
            total = sum([i.amount for i in items])
            inv = FeeInvoice.objects.create(student=s, term=term, total_amount=total)
            invoices.append(inv)
        return invoices
