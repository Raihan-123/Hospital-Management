from django.contrib.auth.decorators import login_required
from django.shortcuts import render


@login_required
def chatbot_page(request):
    """Full-page chatbot view (also embedded as a floating widget on the patient dashboard)."""
    return render(request, "chatbot/chat.html")
