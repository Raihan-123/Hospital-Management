"""
Root URL configuration for the Hospital Management System.

Each Django app owns its own urls.py; this file only wires them together
under sensible URL prefixes.
"""

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path("admin/", admin.site.urls),

    # Public + auth pages
    path("", include("apps.accounts.urls", namespace="accounts")),

    # Role-based dashboards
    path("dashboard/", include("apps.dashboard.urls", namespace="dashboard")),

    # Feature apps
    path("patients/", include("apps.patients.urls", namespace="patients")),
    path("doctors/", include("apps.doctors.urls", namespace="doctors")),
    path("departments/", include("apps.departments.urls", namespace="departments")),
    path("appointments/", include("apps.appointments.urls", namespace="appointments")),
    path("chatbot/", include("apps.chatbot.urls", namespace="chatbot")),

    # REST API
    path("api/", include("apps.doctors.api_urls")),
    path("api/", include("apps.departments.api_urls")),
    path("api/", include("apps.appointments.api_urls")),
    path("api/", include("apps.chatbot.api_urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
