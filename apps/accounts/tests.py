from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model

User = get_user_model()


class RegistrationTests(TestCase):
    def test_patient_can_register(self):
        response = self.client.post(reverse("accounts:register"), {
            "username": "john",
            "first_name": "John",
            "last_name": "Doe",
            "email": "john@example.com",
            "password1": "StrongPass123!",
            "password2": "StrongPass123!",
        })
        self.assertEqual(response.status_code, 302)
        user = User.objects.get(username="john")
        self.assertEqual(user.role, User.Role.PATIENT)

    def test_duplicate_email_rejected(self):
        User.objects.create_user(username="existing", email="dup@example.com", password="pw12345678")
        response = self.client.post(reverse("accounts:register"), {
            "username": "newuser",
            "first_name": "A",
            "last_name": "B",
            "email": "dup@example.com",
            "password1": "StrongPass123!",
            "password2": "StrongPass123!",
        })
        self.assertEqual(response.status_code, 200)  # form re-rendered with error
        self.assertFalse(User.objects.filter(username="newuser").exists())


class LoginTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="jane", email="jane@example.com", password="pw12345678")

    def test_login_with_username(self):
        ok = self.client.login(username="jane", password="pw12345678")
        self.assertTrue(ok)

    def test_login_with_email(self):
        ok = self.client.login(username="jane@example.com", password="pw12345678")
        self.assertTrue(ok)


class RolePermissionTests(TestCase):
    def test_default_role_is_patient(self):
        user = User.objects.create_user(username="p1", email="p1@example.com", password="pw12345678")
        self.assertTrue(user.is_patient)
        self.assertFalse(user.is_doctor)
