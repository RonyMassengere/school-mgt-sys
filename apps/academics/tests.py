from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Faculty, Program, AcademicSession, Semester, Course, CurriculumUnit
from .serializers import CurriculumUnitSerializer

User = get_user_model()


class AcademicsTests(TestCase):
    def test_curriculum_unit_maps_a_catalog_course_to_session_and_semester(self):
        faculty = Faculty.objects.create(name='Faculty of Science', code='FOS')
        program = Program.objects.create(faculty=faculty, name='Computer Science', code='BSCS', duration_years=4)
        session = AcademicSession.objects.create(
            name='2026/2027',
            start_date='2026-09-01',
            end_date='2027-07-31',
            is_current=True,
        )
        semester = Semester.objects.create(
            session=session,
            name='Semester 1',
            start_date='2026-09-01',
            end_date='2026-12-31',
            is_current=True,
        )
        course = Course.objects.create(code='CSC101', title='Intro to Computing', credit_hours=3)

        valid_serializer = CurriculumUnitSerializer(data={
            'program': program.id,
            'course': course.id,
            'session': session.id,
            'semester': semester.id,
        })
        self.assertTrue(valid_serializer.is_valid(), valid_serializer.errors)
        self.assertEqual(valid_serializer.validated_data['program'], program)
        self.assertEqual(valid_serializer.validated_data['course'], course)

        curriculum_unit = CurriculumUnit.objects.create(
            program=program,
            course=course,
            session=session,
            semester=semester,
        )

        self.assertEqual(curriculum_unit.semester_label, 'Semester 1')
        self.assertEqual(curriculum_unit.academic_level_label, '2026/2027 - Semester 1')

    def test_curriculum_unit_rejects_semester_outside_session(self):
        faculty = Faculty.objects.create(name='Faculty of Science', code='FOS')
        program = Program.objects.create(faculty=faculty, name='Computer Science', code='BSCS', duration_years=4)
        session_a = AcademicSession.objects.create(
            name='2026/2027',
            start_date='2026-09-01',
            end_date='2027-07-31',
        )
        session_b = AcademicSession.objects.create(
            name='2027/2028',
            start_date='2027-09-01',
            end_date='2028-07-31',
        )
        semester_b = Semester.objects.create(
            session=session_b,
            name='Semester 1',
            start_date='2027-09-01',
            end_date='2027-12-31',
        )
        course = Course.objects.create(code='CSC201', title='Data Structures', credit_hours=3)

        serializer = CurriculumUnitSerializer(data={
            'program': program.id,
            'course': course.id,
            'session': session_a.id,
            'semester': semester_b.id,
        })

        self.assertFalse(serializer.is_valid())
        self.assertIn('semester', serializer.errors)

