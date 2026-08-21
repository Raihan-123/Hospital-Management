from django.urls import path
from . import views

app_name = "appointments"

urlpatterns = [
    path("book/<int:doctor_id>/", views.book_appointment, name="book"),
    path("mine/", views.my_appointments, name="my_appointments"),
    path("<int:pk>/", views.appointment_detail, name="detail"),
    path("<int:pk>/cancel/", views.cancel_appointment, name="cancel"),
    path("doctor/queue/", views.doctor_appointments, name="doctor_appointments"),
    path("<int:pk>/status/", views.update_appointment_status, name="update_status"),
]
