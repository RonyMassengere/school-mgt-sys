from django.db import models, transaction
from django.utils import timezone
from django.core.exceptions import ValidationError


class AcademicSession(models.Model):
    name = models.CharField(max_length=32, unique=True)
    start_date = models.DateField()
    end_date = models.DateField()
    is_current = models.BooleanField(default=False)

    class Meta:
        ordering = ('-start_date',)

    def clean(self):
        if self.start_date and self.end_date and self.start_date > self.end_date:
            raise ValidationError('start_date must be before end_date')

    def save(self, *args, **kwargs):
        self.clean()
        with transaction.atomic():
            if self.is_current:
                # unset other sessions
                AcademicSession.objects.filter(is_current=True).exclude(pk=self.pk).update(is_current=False)
            super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Term(models.Model):
    session = models.ForeignKey('academics.AcademicSession', on_delete=models.CASCADE, related_name='terms')
    name = models.CharField(max_length=32)
    start_date = models.DateField()
    end_date = models.DateField()
    is_current = models.BooleanField(default=False)
    is_closed = models.BooleanField(default=False)

    class Meta:
        unique_together = ('session', 'name')
        ordering = ('-start_date',)

    def clean(self):
        if self.start_date and self.end_date and self.start_date > self.end_date:
            raise ValidationError('start_date must be before end_date')

    def save(self, *args, **kwargs):
        self.clean()
        with transaction.atomic():
            if self.is_current:
                # unset other terms across all sessions (per spec only one Term is_current at any point)
                Term.objects.filter(is_current=True).exclude(pk=self.pk).update(is_current=False)
            super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.session.name} - {self.name}"


class ClassLevel(models.Model):
    name = models.CharField(max_length=64)
    code = models.CharField(max_length=16, unique=True)

    def __str__(self):
        return f"{self.name} ({self.code})"


class ClassStream(models.Model):
    class_level = models.ForeignKey('academics.ClassLevel', on_delete=models.CASCADE, related_name='streams')
    name = models.CharField(max_length=64)
    room_number = models.CharField(max_length=32, blank=True, null=True)

    class Meta:
        unique_together = ('class_level', 'name')

    def __str__(self):
        return f"{self.class_level.code} - {self.name}"


class Course(models.Model):
    code = models.CharField(max_length=32, unique=True)
    title = models.CharField(max_length=128)
    description = models.TextField(blank=True)
    credit_hours = models.DecimalField(max_digits=4, decimal_places=1, default=1.0)

    def __str__(self):
        return f"{self.code} - {self.title}"


class CourseAssignment(models.Model):
    # teacher profile located in teachers app (scaffold later); use string reference
    teacher = models.ForeignKey('teachers.TeacherProfile', on_delete=models.CASCADE, related_name='assignments')
    course = models.ForeignKey('academics.Course', on_delete=models.CASCADE, related_name='assignments')
    stream = models.ForeignKey('academics.ClassStream', on_delete=models.CASCADE, related_name='assignments')
    term = models.ForeignKey('academics.Term', on_delete=models.CASCADE, related_name='assignments')

    class Meta:
        unique_together = ('teacher', 'course', 'stream', 'term')

    def __str__(self):
        return f"{self.course.code} @ {self.stream} ({self.term.name}) by {self.teacher}"
