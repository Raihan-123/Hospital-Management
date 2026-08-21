from django.contrib.auth import login, logout
from django.contrib.auth.views import LoginView
from django.contrib import messages
from django.shortcuts import render, redirect
from django.urls import reverse_lazy
from django.views.generic import CreateView, TemplateView

from .forms import PatientRegistrationForm, EmailOrUsernameAuthenticationForm


class HomeView(TemplateView):
    """Public landing page."""

    template_name = "accounts/home.html"


class RegisterView(CreateView):
    """Public self-registration — always creates a PATIENT account."""

    form_class = PatientRegistrationForm
    template_name = "accounts/register.html"
    success_url = reverse_lazy("accounts:login")

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Account created successfully. Please log in.")
        return response


class HospitalLoginView(LoginView):
    """Login view supporting username or email, redirecting by role."""

    template_name = "accounts/login.html"
    authentication_form = EmailOrUsernameAuthenticationForm
    redirect_authenticated_user = True


def logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect("accounts:login")
