from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from apps.academics.models import AcademicSession, Term, ClassLevel, ClassStream, Course, CourseAssignment
from apps.teachers.models import TeacherProfile
from .models import StudentProfile, Enrollment

User = get_user_model()

