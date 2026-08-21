from django.conf import settings
from django.db import models


class DoctorProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="doctor_profile")
    department = models.ForeignKey("departments.Department", on_delete=models.SET_NULL, null=True, related_name="doctors")
    full_name = models.CharField(max_length=150)
    specialization = models.CharField(max_length=100, db_index=True)
    qualification = models.CharField(max_length=200, blank=True)
    experience = models.PositiveIntegerField(default=0, help_text="Years of experience.")
    consultation_fee = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    phone = models.CharField(max_length=20, blank=True)
    bio = models.TextField(blank=True)
    profile_image = models.ImageField(upload_to="doctors/", blank=True, null=True)
    is_available = models.BooleanField(default=True, help_text="Whether this doctor currently accepts new appointments.")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["full_name"]
        indexes = [models.Index(fields=["specialization"]), models.Index(fields=["is_available"])]

    def __str__(self):
        return f"Dr. {self.full_name} ({self.specialization})"

    def available_today(self):
        from datetime import date
        day_name = date.today().strftime("%A")
        return self.availability_slots.filter(day=day_name, is_available=True).exists()


class DoctorAvailability(models.Model):
    class Day(models.TextChoices):
        MONDAY = "Monday", "Monday"
        TUESDAY = "Tuesday", "Tuesday"
        WEDNESDAY = "Wednesday", "Wednesday"
        THURSDAY = "Thursday", "Thursday"
        FRIDAY = "Friday", "Friday"
        SATURDAY = "Saturday", "Saturday"
        SUNDAY = "Sunday", "Sunday"

    doctor = models.ForeignKey(DoctorProfile, on_delete=models.CASCADE, related_name="availability_slots")
    day = models.CharField(max_length=10, choices=Day.choices)
    start_time = models.TimeField()
    end_time = models.TimeField()
    is_available = models.BooleanField(default=True)

    class Meta:
        ordering = ["day", "start_time"]
        unique_together = ("doctor", "day", "start_time")
        indexes = [models.Index(fields=["doctor", "day"])]

    def __str__(self):
        return f"{self.doctor} — {self.day} {self.start_time}-{self.end_time}"

    def clean(self):
        from django.core.exceptions import ValidationError
        if self.start_time and self.end_time and self.start_time >= self.end_time:
            raise ValidationError("Start time must be before end time.")
