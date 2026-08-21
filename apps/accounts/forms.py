"""
Forms for registration and login.

Public self-registration always creates a PATIENT account. Doctor and
Admin accounts are deliberately NOT self-serve — they are created by an
administrator (via Django Admin or an internal-only view added in a later
phase) so random visitors cannot grant themselves elevated roles.
"""

from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm

from .models import User


class PatientRegistrationForm(UserCreationForm):
    email = forms.EmailField(required=True)
    first_name = forms.CharField(required=True, max_length=150)
    last_name = forms.CharField(required=True, max_length=150)

    class Meta:
        model = User
        fields = ["username", "first_name", "last_name", "email", "password1", "password2"]

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = User.Role.PATIENT
        user.email = self.cleaned_data["email"]
        if commit:
            user.save()
        return user

    def clean_email(self):
        email = self.cleaned_data["email"]
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email


class EmailOrUsernameAuthenticationForm(AuthenticationForm):
    """Allows logging in with either username or email in the same field."""

    username = forms.CharField(label="Username or Email")
