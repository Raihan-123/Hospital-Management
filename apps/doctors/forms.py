from django import forms
from .models import DoctorProfile


class DoctorSearchForm(forms.Form):
    q = forms.CharField(required=False, label="Search")
    department = forms.CharField(required=False)
    specialization = forms.CharField(required=False)
    available_today = forms.BooleanField(required=False)
    max_fee = forms.DecimalField(required=False, min_value=0)
