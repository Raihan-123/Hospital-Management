"""
Appointment booking + management views.

Access rules enforced here:
- Only patients can book appointments, and only for themselves.
- Patients can only ever see/cancel their own appointments (never another
  patient's — see `my_appointments` and `cancel_appointment`).
- Doctors can only see/update appointments where they are the doctor.
"""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.shortcuts import render, redirect, get_object_or_404

from apps.doctors.models import DoctorProfile
from apps.patients.models import PatientProfile
from .models import Appointment
from .forms import BookAppointmentForm, DoctorStatusUpdateForm


@login_required
def book_appointment(request, doctor_id):
    if not request.user.is_patient:
        messages.error(request, "Only patients can book appointments.")
        return redirect("dashboard:redirect")

    doctor = get_object_or_404(DoctorProfile, pk=doctor_id, is_available=True)
    patient_profile, _ = PatientProfile.objects.get_or_create(
        user=request.user, defaults={"full_name": request.user.get_full_name() or request.user.username}
    )

    if request.method == "POST":
        form = BookAppointmentForm(request.POST, doctor=doctor)
        if form.is_valid():
            appointment = form.save(commit=False)
            appointment.doctor = doctor
            appointment.patient = patient_profile
            appointment.status = Appointment.Status.PENDING
            try:
                with transaction.atomic():
                    appointment.full_clean()
                    appointment.save()
            except IntegrityError:
                messages.error(request, "This slot was just booked by someone else. Please pick another time.")
            else:
                messages.success(request, f"Appointment requested with Dr. {doctor.full_name}.")
                return redirect("appointments:my_appointments")
    else:
        form = BookAppointmentForm(doctor=doctor)

    return render(request, "appointments/book.html", {"form": form, "doctor": doctor})


@login_required
def my_appointments(request):
    if not request.user.is_patient:
        messages.error(request, "This page is only available to patients.")
        return redirect("dashboard:redirect")

    profile = getattr(request.user, "patient_profile", None)
    appointments = (
        Appointment.objects.filter(patient=profile).select_related("doctor", "doctor__department")
        if profile else Appointment.objects.none()
    )
    upcoming = [a for a in appointments if a.is_upcoming]
    past = [a for a in appointments if not a.is_upcoming]
    return render(request, "appointments/my_appointments.html", {"upcoming": upcoming, "past": past})


@login_required
def appointment_detail(request, pk):
    appointment = get_object_or_404(Appointment.objects.select_related("doctor", "patient"), pk=pk)

    # Privacy: a patient may only view their own appointment; a doctor
    # may only view appointments where they are the assigned doctor.
    is_owner_patient = request.user.is_patient and getattr(request.user, "patient_profile", None) == appointment.patient
    is_owner_doctor = request.user.is_doctor and getattr(request.user, "doctor_profile", None) == appointment.doctor
    if not (is_owner_patient or is_owner_doctor or request.user.is_staff):
        raise PermissionDenied("You do not have access to this appointment.")

    return render(request, "appointments/detail.html", {"appointment": appointment})


@login_required
def cancel_appointment(request, pk):
    appointment = get_object_or_404(Appointment, pk=pk)
    is_owner_patient = request.user.is_patient and getattr(request.user, "patient_profile", None) == appointment.patient
    if not is_owner_patient:
        raise PermissionDenied("You can only cancel your own appointments.")

    if request.method == "POST":
        appointment.status = Appointment.Status.CANCELLED
        appointment.save(update_fields=["status", "updated_at"])
        messages.success(request, "Appointment cancelled.")
        return redirect("appointments:my_appointments")

    return render(request, "appointments/cancel_confirm.html", {"appointment": appointment})


@login_required
def doctor_appointments(request):
    if not request.user.is_doctor:
        messages.error(request, "This page is only available to doctors.")
        return redirect("dashboard:redirect")

    profile = getattr(request.user, "doctor_profile", None)
    appointments = (
        Appointment.objects.filter(doctor=profile).select_related("patient")
        if profile else Appointment.objects.none()
    )
    return render(request, "appointments/doctor_appointments.html", {"appointments": appointments})


@login_required
def update_appointment_status(request, pk):
    appointment = get_object_or_404(Appointment, pk=pk)
    is_owner_doctor = request.user.is_doctor and getattr(request.user, "doctor_profile", None) == appointment.doctor
    if not is_owner_doctor:
        raise PermissionDenied("Only the assigned doctor can update this appointment.")

    if request.method == "POST":
        form = DoctorStatusUpdateForm(request.POST, instance=appointment)
        if form.is_valid():
            form.save()
            messages.success(request, "Appointment updated.")
            return redirect("appointments:doctor_appointments")
    else:
        form = DoctorStatusUpdateForm(instance=appointment)

    return render(request, "appointments/update_status.html", {"form": form, "appointment": appointment})
