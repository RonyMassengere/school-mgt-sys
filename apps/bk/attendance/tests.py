from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from apps.academics.models import AcademicSession, Term, ClassLevel, ClassStream, Course, CourseAssignment
from apps.teachers.models import TeacherProfile
from apps.students.models import StudentProfile
from .models import AttendanceRecord

User = get_user_model()


class AttendanceTests(TestCase):
    def setUp(self):
        self.registrar = User.objects.create_user(email='areg@example.com', username='areg', password='pass12345', role='REGISTRAR', is_active=True)
        self.client.force_login(self.registrar)
        session = AcademicSession.objects.create(name='2026/2027', start_date='2026-01-01', end_date='2026-12-31', is_current=True)
        term = Term.objects.create(session=session, name='Term 1', start_date='2026-01-01', end_date='2026-04-30', is_current=True)
        level = ClassLevel.objects.create(name='Senior 1', code='S1')
        self.stream = ClassStream.objects.create(class_level=level, name='North')
        student_user = User.objects.create_user(email='astu@example.com', username='astu', password='pass12345', role='STUDENT', is_active=True)
        self.student = StudentProfile.objects.create(user=student_user, current_stream=self.stream)

    def test_bulk_register_and_summary(self):
        url = reverse('attendance_register')
        payload = {'records': [{'student': self.student.id, 'stream': self.stream.id, 'date': '2026-02-01', 'status': 'PRESENT'}]}
        resp = self.client.post(url, payload, content_type='application/json')
        self.assertEqual(resp.status_code, 201)
        # check summary
        url2 = reverse('attendance_summary')
        resp2 = self.client.get(url2)
        self.assertEqual(resp2.status_code, 200)
        self.assertIn('attendance_percentage', resp2.json())
