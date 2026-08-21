from rest_framework import serializers
from .models import DoctorProfile, DoctorAvailability


class DoctorAvailabilitySerializer(serializers.ModelSerializer):
    class Meta:
        model = DoctorAvailability
        fields = ["id", "day", "start_time", "end_time", "is_available"]


class DoctorProfileSerializer(serializers.ModelSerializer):
    department_name = serializers.CharField(source="department.name", read_only=True)
    availability_slots = DoctorAvailabilitySerializer(many=True, read_only=True)
    available_today = serializers.SerializerMethodField()

    class Meta:
        model = DoctorProfile
        fields = [
            "id", "full_name", "department", "department_name", "specialization",
            "qualification", "experience", "consultation_fee", "bio",
            "is_available", "available_today", "availability_slots",
        ]

    def get_available_today(self, obj):
        return obj.available_today()
