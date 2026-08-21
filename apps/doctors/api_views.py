from rest_framework import viewsets, permissions, filters

from .models import DoctorProfile
from .serializers import DoctorProfileSerializer


class DoctorViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = DoctorProfile.objects.filter(is_available=True).select_related("department").prefetch_related("availability_slots")
    serializer_class = DoctorProfileSerializer
    permission_classes = [permissions.AllowAny]
    filter_backends = [filters.SearchFilter]
    search_fields = ["full_name", "specialization", "department__name"]
