from rest_framework import viewsets, permissions
from .models import Appointment
from .serializers import AppointmentSerializer


class IsOwnerOrDoctor(permissions.BasePermission):
    """Patients see only their own appointments; doctors see only theirs."""

    def has_object_permission(self, request, view, obj):
        user = request.user
        if user.is_staff:
            return True
        if user.is_patient:
            return getattr(user, "patient_profile", None) == obj.patient
        if user.is_doctor:
            return getattr(user, "doctor_profile", None) == obj.doctor
        return False


class AppointmentViewSet(viewsets.ModelViewSet):
    serializer_class = AppointmentSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrDoctor]

    def get_queryset(self):
        user = self.request.user
        qs = Appointment.objects.select_related("doctor", "patient")
        if user.is_staff:
            return qs
        if user.is_patient:
            return qs.filter(patient__user=user)
        if user.is_doctor:
            return qs.filter(doctor__user=user)
        return Appointment.objects.none()
