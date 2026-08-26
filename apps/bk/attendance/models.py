from django.db import models
from django.core.exceptions import ValidationError


class AttendanceRecord(models.Model):
    STATUS_CHOICES = (
        ('PRESENT', 'Present'),
        ('ABSENT', 'Absent'),
        ('LATE', 'Late'),
        ('EXCUSED', 'Excused'),
    )

    student = models.ForeignKey(
        'students.StudentProfile',
        on_delete=models.CASCADE,
        related_name='attendance_records'
    )
    student_class = models.ForeignKey(
        'academics.Class',
        on_delete=models.CASCADE,
        related_name='attendance_records',
        null='True',
        blank='True'
    )
    date = models.DateField()
    status = models.CharField(max_length=16, choices=STATUS_CHOICES)
    remarks = models.CharField(max_length=255, blank=True, null=True)

    class Meta:
        unique_together = ('student', 'student_class', 'date')
        ordering = ('-date',)

    def clean(self):
        # Validate against student's assigned class if set
        if self.student_id and self.student.current_class and self.student.current_class_id != self.student_class_id:
            raise ValidationError('Student current assigned class does not match this attendance class record.')

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)

    def __str__(self):
        identifier = self.student.student_number or self.student.registration_number or f"ID-{self.student_id}"
        return f"{self.date} | {identifier} - {self.get_status_display()}"