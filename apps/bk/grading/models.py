from django.db import models, transaction
from django.core.exceptions import ValidationError
from django.utils import timezone


class GradeRecord(models.Model):
    enrollment = models.OneToOneField('students.Enrollment', on_delete=models.CASCADE, related_name='grade')
    ca_score = models.DecimalField(max_digits=5, decimal_places=2, default=0.0)
    exam_score = models.DecimalField(max_digits=5, decimal_places=2, default=0.0)
    total_score = models.DecimalField(max_digits=6, decimal_places=2, default=0.0)
    grade_letter = models.CharField(max_length=2, blank=True)
    remarks = models.TextField(blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    def clean(self):
        if self.ca_score is not None and self.ca_score > 40.0:
            raise ValidationError({'ca_score': 'CA score cannot exceed 40.0.'})
        if self.exam_score is not None and self.exam_score > 60.0:
            raise ValidationError({'exam_score': 'Exam score cannot exceed 60.0.'})

    GRADE_MAP = [
        (80, 'A'),
        (70, 'B'),
        (60, 'C'),
        (50, 'D'),
        (0, 'F'),
    ]

    def compute_total_and_grade(self):
        total = (self.ca_score or 0) + (self.exam_score or 0)
        self.total_score = total
        for threshold, letter in self.GRADE_MAP:
            if total >= threshold:
                self.grade_letter = letter
                break

    def save(self, *args, **kwargs):
        # Prevent updates if the term is closed
        term = None
        try:
            term = self.enrollment.course_assignment.term
        except Exception:
            term = None
        if term and getattr(term, 'is_closed', False):
            raise ValidationError('Cannot modify grades for closed term.')
        self.clean()
        self.compute_total_and_grade()
        super().save(*args, **kwargs)
