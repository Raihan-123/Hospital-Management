from django.db.models import Q
from django.views.generic import ListView, DetailView

from .models import DoctorProfile
from .forms import DoctorSearchForm


class DoctorListView(ListView):
    model = DoctorProfile
    template_name = "doctors/doctor_list.html"
    context_object_name = "doctors"
    paginate_by = 12

    def get_queryset(self):
        qs = DoctorProfile.objects.filter(is_available=True).select_related("department")
        form = DoctorSearchForm(self.request.GET or None)
        if form.is_valid():
            data = form.cleaned_data
            if data.get("q"):
                qs = qs.filter(Q(full_name__icontains=data["q"]) | Q(specialization__icontains=data["q"]))
            if data.get("department"):
                qs = qs.filter(department__name__iexact=data["department"])
            if data.get("specialization"):
                qs = qs.filter(specialization__icontains=data["specialization"])
            if data.get("max_fee"):
                qs = qs.filter(consultation_fee__lte=data["max_fee"])
            if data.get("available_today"):
                from datetime import date
                today_name = date.today().strftime("%A")
                qs = qs.filter(availability_slots__day=today_name, availability_slots__is_available=True).distinct()
        return qs.order_by("full_name")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["form"] = DoctorSearchForm(self.request.GET or None)
        return ctx


class DoctorDetailView(DetailView):
    model = DoctorProfile
    template_name = "doctors/doctor_detail.html"
    context_object_name = "doctor"

    def get_queryset(self):
        return DoctorProfile.objects.select_related("department").prefetch_related("availability_slots")
