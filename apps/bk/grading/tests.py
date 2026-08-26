from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from apps.academics.models import AcademicSession, Term, ClassLevel, ClassStream, Course, CourseAssignment
from apps.teachers.models import TeacherProfile
from apps.students.models import StudentProfile, Enrollment
from .models import GradeRecord

User = get_user_model()


class GradingTests(TestCase):
    def setUp(self):
        # create data
        self.teacher_user = User.objects.create_user(email='gt@example.com', username='gt', password='pass12345', role='TEACHER', is_active=True)
        self.teacher_profile = TeacherProfile.objects.create(user=self.teacher_user, employee_number='EMP200')
        session = AcademicSession.objects.create(name='2026/2027', start_date='2026-01-01', end_date='2026-12-31', is_current=True)
        term = Term.objects.create(session=session, name='Term 1', start_date='2026-01-01', end_date='2026-04-30', is_current=True)
        level = ClassLevel.objects.create(name='Senior 1', code='S1')
        stream = ClassStream.objects.create(class_level=level, name='North')
        course = Course.objects.create(code='MTH101', title='Mathematics')
        assignment = CourseAssignment.objects.create(teacher=self.teacher_profile, course=course, stream=stream, term=term)
        student_user = User.objects.create_user(email='gs@example.com', username='gs', password='pass12345', role='STUDENT', is_active=True)
        self.student = StudentProfile.objects.create(user=student_user, current_stream=stream)
        self.enrollment = Enrollment.objects.create(student=self.student, course_assignment=assignment)

    def test_bulk_grade_upsert(self):
        self.client.force_login(self.teacher_user)
        url = reverse('grading_bulk_upsert')
        payload = {'records': [{'enrollment': self.enrollment.id, 'ca_score': 30, 'exam_score': 50}]}
        resp = self.client.post(url, payload, content_type='application/json')
        self.assertEqual(resp.status_code, 200)
        gr = GradeRecord.objects.get(enrollment=self.enrollment)
        self.assertEqual(float(gr.total_score), 80.0)
        self.assertEqual(gr.grade_letter, 'A')

    def test_cannot_upsert_when_term_closed(self):
        term = self.enrollment.course_assignment.term
        term.is_closed = True
        term.save()
        self.client.force_login(self.teacher_user)
        url = reverse('grading_bulk_upsert')
        payload = {'records': [{'enrollment': self.enrollment.id, 'ca_score': 10, 'exam_score': 20}]}
        resp = self.client.post(url, payload, content_type='application/json')
        self.assertEqual(resp.status_code, 400)
