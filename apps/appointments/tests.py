from datetime import date, time, timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from apps.departments.models import Department
from apps.doctors.models import DoctorProfile
from apps.patients.models import PatientProfile
from .models import Appointment

User = get_user_model()


class AppointmentBookingTests(TestCase):
    def setUp(self):
        self.department = Department.objects.create(name="Cardiology")
        self.doctor_user = User.objects.create_user(
            username="doc1", email="doc1@example.com", password="pw12345678", role=User.Role.DOCTOR
        )
        self.doctor = DoctorProfile.objects.create(
            user=self.doctor_user, department=self.department, full_name="House",
            specialization="Cardiologist", consultation_fee=500,
        )
        self.patient_user = User.objects.create_user(
            username="pat1", email="pat1@example.com", password="pw12345678", role=User.Role.PATIENT
        )
        self.patient = PatientProfile.objects.create(user=self.patient_user, full_name="Pat One")
        self.tomorrow = date.today() + timedelta(days=1)

    def test_booking_creates_appointment(self):
        appt = Appointment.objects.create(
            patient=self.patient, doctor=self.doctor, date=self.tomorrow, time=time(10, 0)
        )
        self.assertEqual(appt.status, Appointment.Status.PENDING)

    def test_duplicate_slot_prevented(self):
        Appointment.objects.create(patient=self.patient, doctor=self.doctor, date=self.tomorrow, time=time(10, 0))
        other_patient_user = User.objects.create_user(
            username="pat2", email="pat2@example.com", password="pw12345678", role=User.Role.PATIENT
        )
        other_patient = PatientProfile.objects.create(user=other_patient_user, full_name="Pat Two")
        dup = Appointment(patient=other_patient, doctor=self.doctor, date=self.tomorrow, time=time(10, 0))
        with self.assertRaises(ValidationError):
            dup.full_clean()

    def test_cancellation_frees_the_slot_for_validation(self):
        appt = Appointment.objects.create(
            patient=self.patient, doctor=self.doctor, date=self.tomorrow, time=time(10, 0)
        )
        appt.status = Appointment.Status.CANCELLED
        appt.save()
        other_patient_user = User.objects.create_user(
            username="pat3", email="pat3@example.com", password="pw12345678", role=User.Role.PATIENT
        )
        other_patient = PatientProfile.objects.create(user=other_patient_user, full_name="Pat Three")
        new_appt = Appointment(patient=other_patient, doctor=self.doctor, date=self.tomorrow, time=time(10, 0))
        new_appt.full_clean()  # should not raise


class AppointmentPrivacyTests(TestCase):
    def setUp(self):
        self.department = Department.objects.create(name="Neurology")
        self.doctor_user = User.objects.create_user(
            username="doc2", email="doc2@example.com", password="pw12345678", role=User.Role.DOCTOR
        )
        self.doctor = DoctorProfile.objects.create(
            user=self.doctor_user, department=self.department, full_name="Wilson", specialization="Neurologist",
        )
        self.owner_user = User.objects.create_user(
            username="owner", email="owner@example.com", password="pw12345678", role=User.Role.PATIENT
        )
        self.owner = PatientProfile.objects.create(user=self.owner_user, full_name="Owner Patient")
        self.intruder_user = User.objects.create_user(
            username="intruder", email="intruder@example.com", password="pw12345678", role=User.Role.PATIENT
        )
        PatientProfile.objects.create(user=self.intruder_user, full_name="Intruder Patient")
        self.appt = Appointment.objects.create(
            patient=self.owner, doctor=self.doctor, date=date.today() + timedelta(days=1), time=time(9, 0)
        )

    def test_owner_can_view_appointment(self):
        self.client.login(username="owner", password="pw12345678")
        response = self.client.get(reverse("appointments:detail", args=[self.appt.pk]))
        self.assertEqual(response.status_code, 200)

    def test_other_patient_cannot_view_appointment(self):
        self.client.login(username="intruder", password="pw12345678")
        response = self.client.get(reverse("appointments:detail", args=[self.appt.pk]))
        self.assertEqual(response.status_code, 403)

    def test_other_patient_cannot_cancel_appointment(self):
        self.client.login(username="intruder", password="pw12345678")
        response = self.client.post(reverse("appointments:cancel", args=[self.appt.pk]))
        self.assertEqual(response.status_code, 403)
        self.appt.refresh_from_db()
        self.assertNotEqual(self.appt.status, Appointment.Status.CANCELLED)
