"""
Dashboard app: routes each logged-in user to the correct dashboard based
on their role, and assembles the summary data each dashboard displays.
"""

from datetime import date

from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect

from apps.appointments.models import Appointment
from apps.doctors.models import DoctorProfile
from apps.patients.models import PatientProfile


@login_required
def redirect_by_role(request):
    user = request.user
    if user.is_patient:
        return redirect("dashboard:patient")
    if user.is_doctor:
        return redirect("dashboard:doctor")
    if user.is_admin_role or user.is_staff:
        return redirect("dashboard:admin")
    return redirect("accounts:home")


@login_required
def patient_dashboard(request):
    profile = getattr(request.user, "patient_profile", None)
    upcoming = None
    if profile:
        upcoming = (
            Appointment.objects.filter(patient=profile, date__gte=date.today())
            .exclude(status=Appointment.Status.CANCELLED)
            .select_related("doctor")
            .order_by("date", "time")
            .first()
        )
    return render(request, "dashboard/patient_dashboard.html", {"upcoming_appointment": upcoming})


@login_required
def doctor_dashboard(request):
    profile = getattr(request.user, "doctor_profile", None)
    todays_appointments = []
    upcoming_count = 0
    if profile:
        todays_appointments = (
            Appointment.objects.filter(doctor=profile, date=date.today())
            .exclude(status=Appointment.Status.CANCELLED)
            .select_related("patient")
            .order_by("time")
        )
        upcoming_count = Appointment.objects.filter(
            doctor=profile, date__gte=date.today()
        ).exclude(status=Appointment.Status.CANCELLED).count()
    return render(request, "dashboard/doctor_dashboard.html", {
        "todays_appointments": todays_appointments,
        "upcoming_count": upcoming_count,
    })


@login_required
def admin_dashboard(request):
    if not (request.user.is_admin_role or request.user.is_staff):
        return redirect("dashboard:redirect")

    stats = {
        "total_patients": PatientProfile.objects.count(),
        "total_doctors": DoctorProfile.objects.count(),
        "total_appointments": Appointment.objects.count(),
        "todays_appointments": Appointment.objects.filter(date=date.today()).count(),
        "pending_appointments": Appointment.objects.filter(status=Appointment.Status.PENDING).count(),
        "completed_appointments": Appointment.objects.filter(status=Appointment.Status.COMPLETED).count(),
    }
    return render(request, "dashboard/admin_dashboard.html", {"stats": stats})
