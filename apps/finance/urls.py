from django.urls import path
from .views import FeeStructureListCreateView, BulkInvoiceGenerateView, PaymentCreateView, StudentInvoicesView

urlpatterns = [
    path('fee-structures/', FeeStructureListCreateView.as_view(), name='finance_fee_structures'),
    path('invoices/generate-term/', BulkInvoiceGenerateView.as_view(), name='finance_generate_invoices'),
    path('payments/', PaymentCreateView.as_view(), name='finance_payments'),
    path('invoices/student/<int:student_id>/', StudentInvoicesView.as_view(), name='finance_invoices_by_student'),
]
