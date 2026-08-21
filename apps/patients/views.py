from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect

from .models import PatientProfile
from .forms import PatientProfileForm


def _ensure_patient(request):
    """Guard: only PATIENT-role users may access these views."""
    return request.user.is_authenticated and request.user.is_patient


@login_required
def my_profile(request):
    if not _ensure_patient(request):
        messages.error(request, "This page is only available to patients.")
        return redirect("dashboard:redirect")

    profile, _created = PatientProfile.objects.get_or_create(
        user=request.user, defaults={"full_name": request.user.get_full_name() or request.user.username}
    )

    if request.method == "POST":
        form = PatientProfileForm(request.POST, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, "Profile updated successfully.")
            return redirect("patients:profile")
    else:
        form = PatientProfileForm(instance=profile)

    return render(request, "patients/profile.html", {"form": form, "profile": profile})
