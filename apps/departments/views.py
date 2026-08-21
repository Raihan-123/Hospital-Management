from django.shortcuts import render, get_object_or_404
from django.views.generic import ListView, DetailView

from .models import Department


class DepartmentListView(ListView):
    model = Department
    template_name = "departments/department_list.html"
    context_object_name = "departments"


class DepartmentDetailView(DetailView):
    model = Department
    template_name = "departments/department_detail.html"
    context_object_name = "department"
