from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from django.contrib.auth import get_user_model
from .models import EmailVerificationToken

User = get_user_model()


class AccountsTests(TestCase):
    def test_user_creation_and_email_token_auto_created(self):
        user = User.objects.create_user(email='testuser@example.com', username='testuser', password='pass12345')
        self.assertFalse(user.is_active)
        # token should be created
        token = EmailVerificationToken.objects.get(user=user)
        self.assertIsNotNone(token)
        self.assertTrue(token.is_valid())

    def test_email_verification_flow(self):
        user = User.objects.create_user(email='verifyme@example.com', username='verifyme', password='pass12345')
        token = EmailVerificationToken.objects.get(user=user)
        # simulate verify serializer
        url = reverse('verify_email')
        resp = self.client.post(url, {'token': str(token.id)})
        self.assertEqual(resp.status_code, 200)
        user.refresh_from_db()
        token.refresh_from_db()
        self.assertTrue(user.is_active)
        self.assertTrue(token.used)

    def test_login_rejects_inactive(self):
        user = User.objects.create_user(email='inactive@example.com', username='inactive', password='pass12345')
        url = reverse('token_obtain_pair')
        resp = self.client.post(url, {'email': 'inactive@example.com', 'password': 'pass12345'})
        self.assertEqual(resp.status_code, 401)  # simplejwt returns 401 for bad credentials
