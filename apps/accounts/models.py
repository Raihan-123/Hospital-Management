"""
Custom user model for the Hospital Management System.

We extend Django's AbstractUser instead of the default User so we can
attach a `role` field (PATIENT / DOCTOR / ADMIN) that drives role-based
access control across the whole project.
"""

from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """
    Custom user. `username`/`password` come from AbstractUser.
    `email` is required and used as the practical identifier in forms.
    """

    class Role(models.TextChoices):
        PATIENT = "PATIENT", "Patient"
        DOCTOR = "DOCTOR", "Doctor"
        ADMIN = "ADMIN", "Admin"

    role = models.CharField(
        max_length=10,
        choices=Role.choices,
        default=Role.PATIENT,
        help_text="Determines which dashboard and permissions the user gets.",
    )
    email = models.EmailField(unique=True)

    # Convenience helpers used throughout templates/views instead of
    # comparing raw strings everywhere.
    @property
    def is_patient(self):
        return self.role == self.Role.PATIENT

    @property
    def is_doctor(self):
        return self.role == self.Role.DOCTOR

    @property
    def is_admin_role(self):
        return self.role == self.Role.ADMIN

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"

    class Meta:
        indexes = [models.Index(fields=["role"])]
