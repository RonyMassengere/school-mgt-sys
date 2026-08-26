from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from apps.students.models import StudentProfile
from apps.audit.models import AuditLog

User = get_user_model()


class AuditTests(TestCase):
    def test_model_save_generates_audit(self):
        # create a registrar user
        reg = User.objects.create_user(email='registrar@example.com', username='registrar', password='pass12345')
        reg.role = 'REGISTRAR'
        reg.is_active = True
        reg.is_approved = True
        reg.save()

        # create a student user and StudentProfile which should trigger audit create
        suser = User.objects.create_user(email='student@example.com', username='student', password='pass12345')
        suser.role = 'STUDENT'
        suser.is_active = True
        suser.save()

        StudentProfile.objects.create(user=suser)

        self.assertTrue(AuditLog.objects.filter(action='CREATE', model_name='studentprofile').exists())

    def test_request_logged_by_middleware(self):
        # create registrar and login
        reg = User.objects.create_user(email='registrar2@example.com', username='registrar2', password='pass12345')
        reg.role = 'REGISTRAR'
        reg.is_active = True
        reg.is_approved = True
        reg.save()

        self.client.force_login(reg)

        url = reverse('user_me')
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)

        self.assertTrue(
            AuditLog.objects.filter(action='REQUEST', path__icontains='/api/v1/accounts/users/me/').exists()
        )
