from django.urls import path
from .views import BulkGradeUpsertView, StudentTranscriptView

urlpatterns = [
    path('records/bulk-upsert/', BulkGradeUpsertView.as_view(), name='grading_bulk_upsert'),
    path('transcripts/student/<int:student_id>/', StudentTranscriptView.as_view(), name='grading_transcript_student'),
]
