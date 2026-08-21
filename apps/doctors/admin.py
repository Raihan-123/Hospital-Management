from django.contrib import admin
from .models import DoctorProfile, DoctorAvailability


class DoctorAvailabilityInline(admin.TabularInline):
    model = DoctorAvailability
    extra = 1


@admin.register(DoctorProfile)
class DoctorProfileAdmin(admin.ModelAdmin):
    list_display = ("full_name", "specialization", "department", "experience", "consultation_fee", "is_available")
    list_filter = ("department", "specialization", "is_available")
    search_fields = ("full_name", "specialization", "user__username", "user__email")
    inlines = [DoctorAvailabilityInline]


@admin.register(DoctorAvailability)
class DoctorAvailabilityAdmin(admin.ModelAdmin):
    list_display = ("doctor", "day", "start_time", "end_time", "is_available")
    list_filter = ("day", "is_available")
