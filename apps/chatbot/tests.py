from django.contrib.auth import get_user_model
from django.test import TestCase

from apps.departments.models import Department
from apps.doctors.models import DoctorProfile
from .services import detect_specialization, is_emergency, build_reply, DISCLAIMER

User = get_user_model()


class SpecializationDetectionTests(TestCase):
    def test_stomach_pain_maps_to_gastroenterology(self):
        self.assertEqual(detect_specialization("I have mild pain in stomach"), "Gastroenterology")

    def test_skin_rash_maps_to_dermatology(self):
        self.assertEqual(detect_specialization("I have skin rashes and itching"), "Dermatology")

    def test_unknown_symptom_returns_none(self):
        self.assertIsNone(detect_specialization("asdkjaksjd nonsense text"))


class EmergencyDetectionTests(TestCase):
    def test_chest_pain_flagged_as_emergency(self):
        self.assertTrue(is_emergency("I have severe chest pain"))

    def test_mild_symptom_not_emergency(self):
        self.assertFalse(is_emergency("I have a mild headache"))


class ChatbotConversationFlowTests(TestCase):
    """Covers the multi-turn symptom -> duration -> associated -> doctors flow."""

    def setUp(self):
        self.department = Department.objects.create(name="Gastroenterology")
        self.doctor_user = User.objects.create_user(
            username="gastro1", email="gastro1@example.com", password="pw12345678", role=User.Role.DOCTOR
        )
        DoctorProfile.objects.create(
            user=self.doctor_user, department=self.department, full_name="Chakraborty",
            specialization="Gastroenterology", consultation_fee=600,
        )
        self.patient_user = User.objects.create_user(
            username="pat1", email="pat1@example.com", password="pw12345678", role=User.Role.PATIENT
        )

    def test_symptom_message_asks_duration_with_options(self):
        result, context = build_reply(self.patient_user, "I have mild pain in stomach", {})
        self.assertIn("how long", result["reply"].lower())
        self.assertIn("Few days", result["options"])
        self.assertEqual(context["stage"], "await_duration")
        self.assertEqual(context["specialization"], "Gastroenterology")

    def test_duration_answer_asks_associated_symptoms(self):
        context = {"stage": "await_duration", "specialization": "Gastroenterology", "symptom_label": "stomach pain"}
        result, new_context = build_reply(self.patient_user, "Few days", context)
        self.assertIn("Nausea or vomiting", result["options"])
        self.assertEqual(new_context["stage"], "await_associated")
        self.assertEqual(new_context["duration"], "Few days")

    def test_associated_answer_returns_doctors_and_resets_stage(self):
        context = {
            "stage": "await_associated", "specialization": "Gastroenterology",
            "symptom_label": "stomach pain", "duration": "Few days",
        }
        result, new_context = build_reply(self.patient_user, "Nausea or vomiting", context)
        self.assertIn("Gastroenterology", result["reply"])
        self.assertIn(DISCLAIMER, result["reply"])
        self.assertTrue(any(d["name"] == "Chakraborty" for d in result["doctors"]))
        self.assertEqual(new_context["stage"], "idle")

    def test_generic_booking_intent_asks_whats_going_on(self):
        result, context = build_reply(self.patient_user, "book appointment", {})
        self.assertIn("going on", result["reply"].lower())
        self.assertEqual(context["stage"], "await_symptom")

    def test_await_symptom_stage_then_symptom_starts_duration_flow(self):
        result, context = build_reply(self.patient_user, "I have mild pain in stomach", {"stage": "await_symptom"})
        self.assertEqual(context["stage"], "await_duration")

    def test_show_available_doctors_generic_intent(self):
        result, context = build_reply(self.patient_user, "show available doctor", {})
        self.assertNotIn("Could you tell me a bit more", result["reply"])

    def test_emergency_overrides_any_stage(self):
        context = {"stage": "await_duration", "specialization": "Gastroenterology", "symptom_label": "pain"}
        result, new_context = build_reply(self.patient_user, "I have severe chest pain now", context)
        self.assertTrue(result["emergency"])
        self.assertEqual(new_context["stage"], "idle")

    def test_department_faq_resets_stage(self):
        result, context = build_reply(self.patient_user, "What departments are available?", {"stage": "await_duration"})
        self.assertIn("Gastroenterology", result["reply"])
        self.assertEqual(context["stage"], "idle")
