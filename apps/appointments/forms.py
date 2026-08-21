from django import forms
from django.core.exceptions import ValidationError

from .models import Appointment


class BookAppointmentForm(forms.ModelForm):
    class Meta:
        model = Appointment
        fields = ["date", "time", "reason"]
        widgets = {
            "date": forms.DateInput(attrs={"type": "date"}),
            "time": forms.TimeInput(attrs={"type": "time"}),
            "reason": forms.Textarea(attrs={"rows": 3, "placeholder": "Briefly describe why you're booking"}),
        }

    def __init__(self, *args, doctor=None, **kwargs):
        self.doctor = doctor
        super().__init__(*args, **kwargs)

    def clean_date(self):
        from datetime import date
        value = self.cleaned_data["date"]
        if value < date.today():
            raise ValidationError("Appointment date cannot be in the past.")
        return value

    def clean(self):
        cleaned = super().clean()
        date_ = cleaned.get("date")
        time_ = cleaned.get("time")
        if self.doctor and date_ and time_:
            clash = Appointment.objects.filter(
                doctor=self.doctor, date=date_, time=time_
            ).exclude(status=Appointment.Status.CANCELLED)
            if clash.exists():
                raise ValidationError("This slot is already booked. Please choose another time.")
        return cleaned


class DoctorStatusUpdateForm(forms.ModelForm):
    class Meta:
        model = Appointment
        fields = ["status", "notes"]
