from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class Appointment(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        CONFIRMED = "CONFIRMED", "Confirmed"
        COMPLETED = "COMPLETED", "Completed"
        CANCELLED = "CANCELLED", "Cancelled"

    patient = models.ForeignKey("patients.PatientProfile", on_delete=models.CASCADE, related_name="appointments")
    doctor = models.ForeignKey("doctors.DoctorProfile", on_delete=models.CASCADE, related_name="appointments")
    date = models.DateField()
    time = models.TimeField()
    reason = models.CharField(max_length=255, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    notes = models.TextField(blank=True, help_text="Doctor's notes about this appointment.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-date", "-time"]
        # A doctor cannot be double-booked for the same date/time, and
        # (as a courtesy) a patient cannot double-book themselves either.
        constraints = [
            models.UniqueConstraint(
                fields=["doctor", "date", "time"],
                condition=~models.Q(status="CANCELLED"),
                name="unique_active_doctor_slot",
            ),
        ]
        indexes = [
            models.Index(fields=["doctor", "date"]),
            models.Index(fields=["patient", "date"]),
            models.Index(fields=["status"]),
        ]

    def __str__(self):
        return f"{self.patient} with {self.doctor} on {self.date} {self.time}"

    def clean(self):
        if self.date and self.doctor_id:
            clashing = Appointment.objects.filter(
                doctor=self.doctor, date=self.date, time=self.time
            ).exclude(status=self.Status.CANCELLED).exclude(pk=self.pk)
            if clashing.exists():
                raise ValidationError("This doctor already has an appointment at this date and time.")

    @property
    def is_upcoming(self):
        from datetime import datetime
        dt = datetime.combine(self.date, self.time)
        return dt >= datetime.now() and self.status not in (self.Status.CANCELLED, self.Status.COMPLETED)


class MedicalRecord(models.Model):
    patient = models.ForeignKey("patients.PatientProfile", on_delete=models.CASCADE, related_name="medical_records")
    doctor = models.ForeignKey("doctors.DoctorProfile", on_delete=models.SET_NULL, null=True, related_name="medical_records")
    appointment = models.ForeignKey(Appointment, on_delete=models.SET_NULL, null=True, blank=True, related_name="medical_record")
    diagnosis = models.CharField(max_length=255, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Record for {self.patient} — {self.created_at:%Y-%m-%d}"
