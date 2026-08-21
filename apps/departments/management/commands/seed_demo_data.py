"""
Management command: populate the database with demo departments, doctors,
and availability slots so you can try booking flows and the AI chatbot
right after setup, without manually creating data in /admin/.

Usage:
    python manage.py seed_demo_data
"""

from datetime import time

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.departments.models import Department
from apps.doctors.models import DoctorProfile, DoctorAvailability

User = get_user_model()

DEMO_DOCTORS = [
    ("Cardiology", "Rahul Sharma", "Cardiologist", 10, 800),
    ("Cardiology", "Priya Singh", "Cardiologist", 7, 700),
    ("Dermatology", "Anjali Mehta", "Dermatologist", 6, 500),
    ("Neurology", "Arjun Rao", "Neurologist", 12, 900),
    ("Orthopedics", "Kavita Nair", "Orthopedic Surgeon", 9, 750),
    ("Pediatrics", "Neha Kapoor", "Pediatrician", 8, 450),
    ("ENT", "Vikram Joshi", "ENT Specialist", 5, 400),
    ("Gastroenterology", "Debajyoti Chakraborty", "Gastroenterologist", 16, 700),
    ("General Medicine", "Sunita Rao", "General Physician", 15, 300),
]

DEPARTMENTS = [
    "General Medicine", "Cardiology", "Dermatology", "Neurology",
    "Orthopedics", "Pediatrics", "ENT", "Gynecology", "Dentistry",
    "Gastroenterology",
]


class Command(BaseCommand):
    help = "Seed demo departments, doctors, and availability slots."

    @transaction.atomic
    def handle(self, *args, **options):
        dept_map = {}
        for name in DEPARTMENTS:
            dept, _ = Department.objects.get_or_create(name=name)
            dept_map[name] = dept
        self.stdout.write(self.style.SUCCESS(f"Ensured {len(DEPARTMENTS)} departments."))

        created_count = 0
        for dept_name, full_name, specialization, experience, fee in DEMO_DOCTORS:
            username = full_name.lower().replace(" ", ".")
            user, was_created = User.objects.get_or_create(
                username=username,
                defaults={"email": f"{username}@careplus.demo", "role": User.Role.DOCTOR},
            )
            if was_created:
                user.set_password("demopass123")
                user.save()

            doctor, doc_created = DoctorProfile.objects.get_or_create(
                user=user,
                defaults={
                    "department": dept_map[dept_name],
                    "full_name": full_name,
                    "specialization": specialization,
                    "experience": experience,
                    "consultation_fee": fee,
                    "qualification": "MBBS, MD",
                    "is_available": True,
                },
            )
            if doc_created:
                created_count += 1
                DoctorAvailability.objects.get_or_create(
                    doctor=doctor, day="Monday",
                    defaults={"start_time": time(9, 0), "end_time": time(13, 0)},
                )
                DoctorAvailability.objects.get_or_create(
                    doctor=doctor, day="Wednesday",
                    defaults={"start_time": time(16, 0), "end_time": time(19, 0)},
                )
                from datetime import date
                today_name = date.today().strftime("%A")
                if today_name not in ("Monday", "Wednesday"):
                    DoctorAvailability.objects.get_or_create(
                        doctor=doctor, day=today_name,
                        defaults={"start_time": time(10, 0), "end_time": time(17, 0)},
                    )

        self.stdout.write(self.style.SUCCESS(f"Created {created_count} demo doctors (password: demopass123)."))
        self.stdout.write(self.style.SUCCESS("Seed complete."))