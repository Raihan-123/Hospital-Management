from django.contrib import admin
from .models import Appointment, MedicalRecord


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ("patient", "doctor", "date", "time", "status", "created_at")
    list_filter = ("status", "date", "doctor__department")
    search_fields = ("patient__full_name", "doctor__full_name")
    date_hierarchy = "date"


@admin.register(MedicalRecord)
class MedicalRecordAdmin(admin.ModelAdmin):
    list_display = ("patient", "doctor", "diagnosis", "created_at")
    search_fields = ("patient__full_name", "diagnosis")
