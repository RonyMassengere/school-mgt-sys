from django.db import models
from django.core.exceptions import ValidationError


class AttendanceRecord(models.Model):
    STATUS_CHOICES = (
        ('PRESENT', 'Present'),
        ('ABSENT', 'Absent'),
        ('LATE', 'Late'),
        ('EXCUSED', 'Excused'),
    )
    student = models.ForeignKey('students.StudentProfile', on_delete=models.CASCADE, related_name='attendance_records')
    stream = models.ForeignKey('academics.ClassStream', on_delete=models.CASCADE, related_name='attendance_records')
    date = models.DateField()
    status = models.CharField(max_length=16, choices=STATUS_CHOICES)

    class Meta:
        unique_together = ('student', 'stream', 'date')
        ordering = ('-date',)

    def clean(self):
        # ensure the student's current stream matches the record stream if set
        if self.student.current_stream and self.student.current_stream_id != self.stream_id:
            raise ValidationError('Student current stream does not match attendance stream')

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.date} - {self.student.admission_number} - {self.status}"
