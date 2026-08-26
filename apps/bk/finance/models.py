from django.db import models, transaction
from django.conf import settings
from django.core.validators import MinValueValidator
from django.utils import timezone


class FeeStructure(models.Model):
    class_level = models.ForeignKey('academics.ClassLevel', on_delete=models.CASCADE, related_name='fee_structures')
    term = models.ForeignKey('academics.Term', on_delete=models.CASCADE, related_name='fee_structures')
    category = models.CharField(max_length=64)
    amount = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0.0)])

    class Meta:
        unique_together = ('class_level', 'term', 'category')

    def __str__(self):
        return f"{self.class_level.code} - {self.term.name} - {self.category}: {self.amount}"


class FeeInvoice(models.Model):
    STATUS_CHOICES = (
        ('UNPAID', 'Unpaid'),
        ('PARTIAL', 'Partial'),
        ('PAID', 'Paid'),
    )
    student = models.ForeignKey('students.StudentProfile', on_delete=models.CASCADE, related_name='invoices')
    term = models.ForeignKey('academics.Term', on_delete=models.CASCADE, related_name='invoices')
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.0)
    paid_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.0)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default='UNPAID')
    created_at = models.DateTimeField(auto_now_add=True)

    def recalculate_status(self):
        if self.paid_amount >= self.total_amount and self.total_amount > 0:
            self.status = 'PAID'
        elif self.paid_amount > 0:
            self.status = 'PARTIAL'
        else:
            self.status = 'UNPAID'
        self.save(update_fields=['status'])

    def __str__(self):
        return f"Invoice {self.id} - {self.student} - {self.term.name} ({self.status})"


class PaymentTransaction(models.Model):
    PAYMENT_METHODS = (
        ('CASH', 'Cash'),
        ('BANK_TRANSFER', 'Bank Transfer'),
        ('MOBILE_MONEY', 'Mobile Money'),
    )
    invoice = models.ForeignKey(FeeInvoice, on_delete=models.CASCADE, related_name='transactions')
    amount_paid = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(0.01)])
    payment_method = models.CharField(max_length=32, choices=PAYMENT_METHODS)
    reference_number = models.CharField(max_length=128, unique=True)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    timestamp = models.DateTimeField(default=timezone.now)

    def save(self, *args, **kwargs):
        with transaction.atomic():
            super().save(*args, **kwargs)
            # Recalculate invoice paid_amount and status
            total_paid = sum(tx.amount_paid for tx in self.invoice.transactions.all())
            self.invoice.paid_amount = total_paid
            # set status accordingly
            if total_paid >= self.invoice.total_amount and self.invoice.total_amount > 0:
                self.invoice.status = 'PAID'
            elif total_paid > 0:
                self.invoice.status = 'PARTIAL'
            else:
                self.invoice.status = 'UNPAID'
            self.invoice.save(update_fields=['paid_amount', 'status'])
