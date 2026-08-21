from django.urls import path
from .api_views import ChatbotAPIView

urlpatterns = [
    path("chatbot/", ChatbotAPIView.as_view(), name="chatbot-api"),
]
