from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import ChatSession, ChatMessage
from .services import build_reply


class ChatbotAPIView(APIView):
    """
    POST /api/chatbot/
    Body: {"message": "...", "session_id": <optional int>}

    Response: {
        "reply": str, "options": [str, ...], "doctors": [...],
        "emergency": bool, "session_id": int
    }

    The conversation is multi-turn: ChatSession.context stores which
    question we're waiting on (e.g. "duration", "associated symptoms") so
    each new message continues where the last one left off. Pass back the
    same session_id you received to keep the thread going; omit it (or
    start a new one) to reset the conversation.
    """

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        message_text = (request.data.get("message") or "").strip()
        if not message_text:
            return Response({"error": "message is required"}, status=status.HTTP_400_BAD_REQUEST)

        session_id = request.data.get("session_id")
        if session_id:
            session, _ = ChatSession.objects.get_or_create(pk=session_id, patient=request.user)
        else:
            session = ChatSession.objects.create(patient=request.user)

        ChatMessage.objects.create(session=session, sender=ChatMessage.Sender.PATIENT, message=message_text)

        try:
            result, new_context = build_reply(request.user, message_text, session.context)
        except Exception:
            # The chatbot must keep working even if something upstream fails —
            # degrade to a safe, generic response rather than a 500 error.
            result = {
                "reply": "I'm having trouble processing that right now. You can still browse "
                         "doctors and book appointments directly from the Doctors page.",
                "options": [],
                "doctors": [],
                "emergency": False,
            }
            new_context = {"stage": "idle"}

        session.context = new_context
        session.save(update_fields=["context"])

        ChatMessage.objects.create(session=session, sender=ChatMessage.Sender.AI, message=result["reply"])

        return Response({
            "reply": result["reply"],
            "options": result["options"],
            "doctors": result["doctors"],
            "emergency": result["emergency"],
            "session_id": session.id,
        })
