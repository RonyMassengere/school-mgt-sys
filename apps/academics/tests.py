from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from .models import AcademicSession, Term, ClassLevel, ClassStream, Course
from django.utils import timezone

User = get_user_model()


class AcademicsTests(TestCase):
    def setUp(self):
        # create a registrar user
        self.registrar = User.objects.create_user(email='reg@example.com', username='reg', password='pass12345', role='REGISTRAR', is_active=True)
        self.client.force_login(self.registrar)

    def test_create_session_and_set_current(self):
        url = reverse('academics_sessions')
        resp = self.client.post(url, {'name': '2026/2027', 'start_date': '2026-01-01', 'end_date': '2026-12-31', 'is_current': True}, content_type='application/json')
        self.assertEqual(resp.status_code, 201)
        session = AcademicSession.objects.get(name='2026/2027')
        self.assertTrue(session.is_current)
        # create another and set current should unset previous
        resp2 = self.client.post(url, {'name': '2027/2028', 'start_date': '2027-01-01', 'end_date': '2027-12-31', 'is_current': True}, content_type='application/json')
        self.assertEqual(resp2.status_code, 201)
        session.refresh_from_db()
        other = AcademicSession.objects.get(name='2027/2028')
        self.assertFalse(AcademicSession.objects.get(name='2026/2027').is_current)
        self.assertTrue(other.is_current)

    def test_create_class_level_and_stream(self):
        url = reverse('academics_class_levels')
        resp = self.client.post(url, {'name': 'Senior 1', 'code': 'S1'}, content_type='application/json')
        self.assertEqual(resp.status_code, 201)
        level = ClassLevel.objects.get(code='S1')
        stream_url = reverse('academics_streams')
        resp2 = self.client.post(stream_url, {'class_level': level.id, 'name': 'North'}, content_type='application/json')
        self.assertEqual(resp2.status_code, 201)
        stream = ClassStream.objects.get(name='North')
        self.assertEqual(stream.class_level, level)

    def test_create_course(self):
        url = reverse('academics_courses')
        resp = self.client.post(url, {'code': 'MTH101', 'title': 'Mathematics', 'credit_hours': '1.0'}, content_type='application/json')
        self.assertEqual(resp.status_code, 201)
        course = Course.objects.get(code='MTH101')
        self.assertEqual(course.title, 'Mathematics')
