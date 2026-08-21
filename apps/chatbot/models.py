from django.conf import settings
from django.db import models


class ChatSession(models.Model):
    patient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="chat_sessions")
    created_at = models.DateTimeField(auto_now_add=True)
    context = models.JSONField(
        default=dict, blank=True,
        help_text="Internal conversation state (current stage, symptom, duration, etc.) "
                   "used to drive the multi-turn question flow. Not shown to the patient.",
    )

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Session {self.pk} — {self.patient}"


class ChatMessage(models.Model):
    class Sender(models.TextChoices):
        PATIENT = "PATIENT", "Patient"
        AI = "AI", "AI"

    session = models.ForeignKey(ChatSession, on_delete=models.CASCADE, related_name="messages")
    sender = models.CharField(max_length=10, choices=Sender.choices)
    message = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["timestamp"]

    def __str__(self):
        return f"{self.sender}: {self.message[:50]}"
