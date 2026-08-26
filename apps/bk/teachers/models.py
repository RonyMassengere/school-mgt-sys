from django.db import models
from django.conf import settings


class TeacherProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='teacher_profile')
    employee_number = models.CharField(max_length=64, unique=True)
    qualification = models.CharField(max_length=128, blank=True)
    department = models.CharField(max_length=128, blank=True)

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username} ({self.employee_number})"
