from datetime import time

from django.contrib.auth import get_user_model
from django.test import TestCase

from apps.departments.models import Department
from .models import DoctorProfile, DoctorAvailability

User = get_user_model()


class DoctorCreationTests(TestCase):
    def setUp(self):
        self.department = Department.objects.create(name="Cardiology")
        self.user = User.objects.create_user(
            username="drsmith", email="drsmith@example.com", password="pw12345678", role=User.Role.DOCTOR
        )

    def test_create_doctor_profile(self):
        doctor = DoctorProfile.objects.create(
            user=self.user, department=self.department, full_name="Smith",
            specialization="Cardiologist", experience=5, consultation_fee=800,
        )
        self.assertEqual(doctor.specialization, "Cardiologist")
        self.assertTrue(doctor.is_available)

    def test_doctor_availability_slot(self):
        doctor = DoctorProfile.objects.create(
            user=self.user, department=self.department, full_name="Smith",
            specialization="Cardiologist",
        )
        slot = DoctorAvailability.objects.create(
            doctor=doctor, day="Monday", start_time=time(9, 0), end_time=time(12, 0)
        )
        self.assertEqual(doctor.availability_slots.count(), 1)
        self.assertTrue(slot.is_available)
