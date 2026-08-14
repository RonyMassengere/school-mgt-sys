from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from apps.academics.models import AcademicSession, Term, ClassLevel, ClassStream, Course, CourseAssignment
from .models import TeacherProfile

User = get_user_model()


class TeachersTests(TestCase):
    def setUp(self):
        # create teacher user and profile
        self.teacher_user = User.objects.create_user(email='teach@example.com', username='teach', password='pass12345', role='TEACHER', is_active=True)
        self.teacher_profile = TeacherProfile.objects.create(user=self.teacher_user, employee_number='EMP001')
        # create session/term/class/course and assignment
        session = AcademicSession.objects.create(name='2026/2027', start_date='2026-01-01', end_date='2026-12-31', is_current=True)
        term = Term.objects.create(session=session, name='Term 1', start_date='2026-01-01', end_date='2026-04-30', is_current=True)
        level = ClassLevel.objects.create(name='Senior 1', code='S1')
        stream = ClassStream.objects.create(class_level=level, name='North')
        course = Course.objects.create(code='MTH101', title='Mathematics')
        CourseAssignment.objects.create(teacher=self.teacher_profile, course=course, stream=stream, term=term)

    def test_assigned_courses_view(self):
        self.client.force_login(self.teacher_user)
        url = reverse('teachers_assigned_courses')
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        self.assertIsInstance(resp.json(), list)
        self.assertEqual(len(resp.json()), 1)

    def test_profiles_create_requires_permission(self):
        # normal teacher cannot create profile endpoint
        self.client.force_login(self.teacher_user)
        url = reverse('teachers_profiles')
        resp = self.client.post(url, {'user': self.teacher_user.id, 'employee_number': 'EMP002'}, content_type='application/json')
        self.assertEqual(resp.status_code, 403)
