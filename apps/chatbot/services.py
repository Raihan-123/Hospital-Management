"""
Rule-based AI assistant logic for the chatbot app.

MULTI-TURN conversation engine: asks short follow-up questions with
tappable quick-reply "options" and remembers progress on
`ChatSession.context` between messages. E.g.:

    Patient: "I have mild pain in stomach"
    AI:      "How long have you had this stomach pain?"
              [Less than a day] [Few days] [More than a week] [Comes and goes]
    Patient: "Few days"
    AI:      "Are you noticing any of these along with it?"
              [Nausea or vomiting] [Bloating or gas] [Fever] [None of these]
    Patient: "Nausea or vomiting"
    AI:      "...sounds like something a Gastroenterology specialist would
              be the right place to look into." + doctor cards from the DB

MATCHING STRATEGY: rather than requiring an exact keyword phrase in exact
word order (too brittle for real phrasing — "pain in back" vs "back
pain"), we:
  1. Match each keyword phrase if ALL of its words appear anywhere in the
     message, in any order (_phrase_matches).
  2. Score every specialization by how many of its keywords matched, and
     return the highest-scoring one — so a message that touches several
     specialties still routes to the most strongly-signaled one.
  3. Cover a wide range of everyday synonyms per specialty (see
     SPECIALIZATION_KEYWORDS), not just clinical terminology, since real
     patients write "my head is paining", "loose motion", "running
     nose", etc.

Design principles (unchanged — see README):
  1. The assistant NEVER diagnoses. It only suggests a *possible* relevant
     specialization, using phrasing like "may be suitable for consultation
     with..." — never "you have...".
  2. Doctor names, availability, and appointment data are ALWAYS pulled
     from the database. The assistant never invents them.
  3. Serious/red-flag symptoms always surface an emergency-care warning,
     and this check runs BEFORE anything else, regardless of stage.
  4. Zero external dependencies. If settings.AI_API_URL / AI_API_KEY are
     configured, build_reply() can be extended to call a real NLU service
     first and fall back to this module — the DB lookups and disclaimers
     here remain the source of truth either way.

Public entry point:
    build_reply(user, text, context) -> (result_dict, new_context)
"""

from datetime import date

from django.utils import timezone

from apps.doctors.models import DoctorProfile
from apps.departments.models import Department
from apps.appointments.models import Appointment

DISCLAIMER = (
    "This assistant does not provide a medical diagnosis. For any symptoms "
    "you're concerned about, please consult a qualified doctor."
)

EMERGENCY_WARNING = (
    "⚠️ What you've described could be serious. Please seek immediate "
    "medical attention — visit your nearest emergency room or call your "
    "local emergency number right away. Do not wait for an appointment."
)

DURATION_OPTIONS = ["Less than a day", "Few days", "More than a week", "Comes and goes"]
ASSOCIATED_OPTIONS = ["Nausea or vomiting", "Bloating or gas", "Fever", "None of these"]

# Keyword phrases → specialization. Each phrase matches if ALL its words
# appear anywhere in the message (order doesn't matter). Specializations
# here match Department.name values exactly (see seed_demo_data.py) so
# doctor lookup by department works without a separate mapping table.
SPECIALIZATION_KEYWORDS = {
    "Cardiology": [
        "chest pain", "chest discomfort", "chest tightness", "chest heavy",
        "heart", "cardiac", "palpitation", "heart racing", "heart pounding",
        "irregular heartbeat", "breathless", "difficulty breathing",
        "shortness of breath", "high blood pressure", "hypertension",
        "low blood pressure", "heart attack", "angina",
    ],
    "Neurology": [
        "headache", "head pain", "head paining", "migraine", "seizure",
        "epilepsy", "numbness", "tingling", "dizziness", "dizzy", "giddiness",
        "vertigo", "fainting", "blackout", "memory loss", "confusion",
        "tremor", "shaking hands", "stroke", "slurred speech",
        "weakness one side", "loss of balance",
    ],
    "Dermatology": [
        "skin rash", "rash", "itching", "itchy skin", "acne", "pimples",
        "eczema", "hives", "mole", "skin allergy", "skin infection",
        "psoriasis", "dry skin", "boils", "skin patch", "skin peeling",
        "hair fall", "hair loss",
    ],
    "Orthopedics": [
        "joint pain", "fracture", "broken bone", "back pain", "backache",
        "bone pain", "sprain", "knee pain", "shoulder pain", "arthritis",
        "muscle pain", "spine pain", "neck pain", "hip pain", "ankle pain",
        "ligament", "muscle strain", "body pain joint",
    ],
    "Pediatrics": [
        "my child", "my baby", "my son", "my daughter", "my kid",
        "infant", "toddler", "newborn",
    ],
    "ENT": [
        "sore throat", "throat pain", "ear pain", "earache", "hearing loss",
        "sinus", "sinusitis", "nose bleed", "nosebleed", "tonsil",
        "tonsillitis", "ear infection", "nasal congestion", "blocked nose",
        "stuffy nose", "runny nose", "running nose", "voice loss",
        "hoarseness", "sneezing",
    ],
    "Gynecology": [
        "pregnan", "menstrual", "period pain", "irregular periods",
        "gynec", "pcos", "pcod", "vaginal discharge", "breast pain",
        "missed period",
    ],
    "Dentistry": [
        "tooth", "toothache", "tooth pain", "dental", "gum pain",
        "bleeding gums", "cavity", "tooth decay", "wisdom tooth",
        "mouth ulcer", "sensitive teeth",
    ],
    "Gastroenterology": [
        "stomach", "stomach ache", "stomach pain", "abdominal pain",
        "abdomen pain", "belly pain", "nausea", "vomiting", "throwing up",
        "bloating", "gas trouble", "acid reflux", "heartburn",
        "indigestion", "diarrhea", "loose motion", "constipation",
        "liver", "jaundice", "ulcer", "gastritis", "food poisoning",
    ],
    "General Medicine": [
        "fever", "high temperature", "cold", "cough", "flu", "influenza",
        "fatigue", "body ache", "weakness", "tiredness", "viral infection",
        "not feeling well", "feeling unwell", "feeling sick", "general checkup",
        "chills", "sweating", "throat infection",
    ],
}

# Emergency red-flags checked before anything else, at any conversation
# stage. Also uses order-independent phrase matching.
EMERGENCY_KEYWORDS = [
    "chest pain", "difficulty breathing", "can't breathe", "cannot breathe",
    "trouble breathing", "gasping for air", "severe bleeding", "heavy bleeding",
    "unconscious", "unresponsive", "not responding", "suicidal", "want to die",
    "seizure", "fitting", "stroke", "face drooping", "slurred speech",
    "severe allergic reaction", "anaphylaxis", "swelling throat",
    "coughing blood", "vomiting blood", "severe burn", "choking",
    "poisoning", "overdose", "severe head injury", "loss of consciousness",
    "sudden weakness", "severe abdominal pain", "can't move",
]

CANCEL_INTENT_PHRASES = [
    "cancel my appointment", "cancel appointment", "want to cancel",
    "cancel my booking", "remove my appointment", "don't want the appointment",
]
STATUS_INTENT_PHRASES = [
    "next appointment", "my appointment", "upcoming appointment",
    "when is my appointment", "do i have an appointment", "check my appointment",
    "appointment status", "my booking",
]
DEPARTMENT_INTENT_PHRASES = [
    "what departments", "which departments", "departments available",
    "list of departments", "what specialties", "which specialists",
    "types of doctors", "what specialities",
]
AVAILABILITY_INTENT_PHRASES = [
    "available today", "is any", "available now", "who is available",
    "show available doctor", "show me doctors", "available doctor",
    "any doctor available", "doctor free today", "free slot", "open slot",
]
BOOKING_INTENT_PHRASES = [
    "book appointment", "book an appointment", "make an appointment",
    "schedule appointment", "i want to book", "need an appointment",
    "book a doctor", "consult a doctor", "want to see a doctor",
    "need to see a doctor", "doctor appointment", "schedule a visit",
    "want an appointment", "get an appointment", "fix an appointment",
]


# ---------------------------------------------------------------------------
# Pure helpers (no conversation state)
# ---------------------------------------------------------------------------

# Words that mean the same thing as "pain" in casual phrasing. If any of
# these appear, we also treat "pain" as present — so "knee hurts", "back
# is sore", "shoulder aching" all match a "knee pain" / "back pain" /
# "shoulder pain" keyword without having to list every variant by hand.
PAIN_SYNONYM_WORDS = {"hurt", "hurts", "hurting", "ache", "aches", "aching", "sore", "paining"}


def _normalize(text: str) -> str:
    lowered = text.lower()
    words = {w.strip(".,!?;:") for w in lowered.split()}
    if words & PAIN_SYNONYM_WORDS:
        lowered += " pain"
    return lowered


def _phrase_matches(phrase: str, lowered_text: str) -> bool:
    """
    True if every word in `phrase` appears somewhere in `lowered_text`,
    regardless of order — "back pain" matches both "I have back pain"
    and "I have pain in my back" (and, after _normalize, "my back hurts").
    """
    return all(word in lowered_text for word in phrase.split())


def is_emergency(text: str) -> bool:
    lowered = _normalize(text)
    return any(_phrase_matches(keyword, lowered) for keyword in EMERGENCY_KEYWORDS)


def detect_specialization(text: str):
    """
    Scores every specialization by how many of its keywords matched (each
    match order-independent) and returns the highest-scoring one, so a
    message touching several specialties routes to the strongest signal.
    """
    lowered = _normalize(text)
    scores = {}
    for specialization, keywords in SPECIALIZATION_KEYWORDS.items():
        count = sum(1 for kw in keywords if _phrase_matches(kw, lowered))
        if count:
            scores[specialization] = count
    if not scores:
        return None
    return max(scores, key=scores.get)


def find_available_doctors(specialization: str, limit: int = 5):
    """
    Always queries the real database — never fabricated.

    Matches on the doctor's DEPARTMENT rather than their free-text
    `specialization` job title (e.g. "Cardiologist"), because department
    names line up exactly with what detect_specialization() returns
    (e.g. "Cardiology"), while job titles don't reliably contain the
    department name as a substring ("Gastroenterologist" does not
    contain "Gastroenterology").
    """
    today_name = date.today().strftime("%A")
    qs = (
        DoctorProfile.objects.filter(department__name__iexact=specialization, is_available=True)
        .select_related("department")
        .prefetch_related("availability_slots")
    )
    results = []
    for doctor in qs[:limit]:
        today_slots = doctor.availability_slots.filter(day=today_name, is_available=True)
        results.append({
            "id": doctor.id,
            "name": doctor.full_name,
            "specialization": doctor.specialization,
            "fee": str(doctor.consultation_fee),
            "available_today": today_slots.exists(),
            "slots_today": [f"{s.start_time.strftime('%I:%M %p')}–{s.end_time.strftime('%I:%M %p')}" for s in today_slots],
        })
    return results


def find_doctors_available_today(limit: int = 8):
    """Cross-specialization: any doctor with an open slot today."""
    today_name = date.today().strftime("%A")
    qs = (
        DoctorProfile.objects.filter(
            is_available=True,
            availability_slots__day=today_name,
            availability_slots__is_available=True,
        )
        .select_related("department")
        .prefetch_related("availability_slots")
        .distinct()
    )
    results = []
    for doctor in qs[:limit]:
        today_slots = doctor.availability_slots.filter(day=today_name, is_available=True)
        results.append({
            "id": doctor.id,
            "name": doctor.full_name,
            "specialization": doctor.specialization,
            "fee": str(doctor.consultation_fee),
            "available_today": True,
            "slots_today": [f"{s.start_time.strftime('%I:%M %p')}–{s.end_time.strftime('%I:%M %p')}" for s in today_slots],
        })
    return results


def list_departments():
    return list(Department.objects.values_list("name", flat=True))


def next_appointment_for_user(user):
    profile = getattr(user, "patient_profile", None)
    if not profile:
        return None
    now = timezone.now()
    return (
        Appointment.objects.filter(patient=profile, date__gte=now.date())
        .exclude(status=Appointment.Status.CANCELLED)
        .select_related("doctor")
        .order_by("date", "time")
        .first()
    )


def _result(reply, options=None, doctors=None, emergency=False):
    return {"reply": reply, "options": options or [], "doctors": doctors or [], "emergency": emergency}


# ---------------------------------------------------------------------------
# Stateful conversation engine
# ---------------------------------------------------------------------------

def build_reply(user, text, context=None):
    """
    Advances the conversation by one turn.

    Returns (result_dict, new_context). Callers (the API view) are
    responsible for persisting new_context onto ChatSession.context.
    """
    context = dict(context or {})
    lowered = text.lower().strip()
    stage = context.get("stage", "idle")

    # --- Emergency check ALWAYS takes priority, at any stage ---
    if is_emergency(lowered):
        specialization = context.get("specialization") or detect_specialization(lowered) or "General Medicine"
        doctors = find_available_doctors(specialization)
        reply = (
            f"{EMERGENCY_WARNING}\n\nBased on what you described, a {specialization} "
            f"specialist may also be appropriate for follow-up care once you are safe. "
            f"{DISCLAIMER}"
        )
        return _result(reply, doctors=doctors, emergency=True), {"stage": "idle"}

    # --- Intents that short-circuit any stage and reset the flow ---
    if any(phrase in lowered for phrase in CANCEL_INTENT_PHRASES):
        appt = next_appointment_for_user(user)
        if appt:
            reply = (
                f"I found your upcoming appointment with Dr. {appt.doctor.full_name} on "
                f"{appt.date.strftime('%d %B')} at {appt.time.strftime('%I:%M %p')}. "
                f"You can cancel it from your 'My Appointments' page."
            )
        else:
            reply = "I couldn't find any upcoming appointment on your account to cancel."
        return _result(reply), {"stage": "idle"}

    if any(phrase in lowered for phrase in STATUS_INTENT_PHRASES):
        appt = next_appointment_for_user(user)
        if appt:
            reply = (
                f"Your next appointment is with Dr. {appt.doctor.full_name} "
                f"({appt.doctor.specialization}) on {appt.date.strftime('%d %B')} "
                f"at {appt.time.strftime('%I:%M %p')}. Status: {appt.get_status_display()}."
            )
        else:
            reply = "You don't have any upcoming appointments booked yet."
        return _result(reply), {"stage": "idle"}

    if any(phrase in lowered for phrase in DEPARTMENT_INTENT_PHRASES):
        departments = list_departments()
        reply = ("The hospital currently has: " + ", ".join(departments) + "."
                  if departments else "Department information isn't available right now — please check back soon.")
        return _result(reply), {"stage": "idle"}

    # --- Mid-conversation: waiting for duration ---
    if stage == "await_duration":
        symptom_label = context.get("symptom_label", "this")
        new_context = {**context, "duration": text.strip(), "stage": "await_associated"}
        reply = f"Got it. Are you noticing any of these along with the {symptom_label}?"
        return _result(reply, options=ASSOCIATED_OPTIONS), new_context

    # --- Mid-conversation: waiting for associated symptoms ---
    if stage == "await_associated":
        associated = text.strip()
        specialization = context.get("specialization") or "General Medicine"
        symptom_label = context.get("symptom_label", "your symptoms")
        duration = context.get("duration", "some time")
        doctors = find_available_doctors(specialization)

        extra = "" if associated.lower() == "none of these" else f" with {associated.lower()}"
        reply = (
            f"Thanks for sharing that — {duration.lower()} {symptom_label}{extra} sounds like "
            f"something a {specialization} specialist would be the right place to look into. "
            f"Here are available doctors. {DISCLAIMER}"
        )
        return _result(reply, doctors=doctors), {"stage": "idle"}

    # --- Mid-conversation: we asked "what's going on?" after a generic booking request ---
    if stage == "await_symptom":
        specialization = detect_specialization(lowered)
        if specialization:
            new_context = {"stage": "await_duration", "specialization": specialization, "symptom_label": text.strip()}
            reply = f"Thanks for sharing that. How long have you had this {text.strip().lower()}?"
            return _result(reply, options=DURATION_OPTIONS), new_context
        reply = (
            "Could you tell me a bit more about your symptoms (for example 'stomach pain' or "
            "'skin rash'), or let me know the specialty or doctor you already have in mind?"
        )
        return _result(reply), context  # stay in the same stage and try again

    # --- Fresh message (stage == idle) ---

    # Generic "book an appointment" with no symptom mentioned yet — ask what's going on.
    if any(phrase in lowered for phrase in BOOKING_INTENT_PHRASES) and not detect_specialization(lowered):
        reply = (
            "Of course — I'd be glad to help you book with the right specialist. Could you "
            "tell me a little about what's going on? It could be something specific like a "
            "heart or joint concern, a skin issue, or ongoing pain — or if you already have a "
            "specialty or doctor in mind, just let me know."
        )
        return _result(reply), {"stage": "await_symptom"}

    # Generic "show me available doctors" with no symptom mentioned — cross-specialization list.
    if any(phrase in lowered for phrase in AVAILABILITY_INTENT_PHRASES) and not detect_specialization(lowered):
        doctors = find_doctors_available_today()
        reply = ("Here are doctors with open slots today across departments." if doctors
                  else "No doctors have open slots today. You can still browse all doctors and book for another day.")
        return _result(reply, doctors=doctors), {"stage": "idle"}

    # A symptom was mentioned directly — start the duration/associated-symptom flow.
    specialization = detect_specialization(lowered)
    if specialization:
        new_context = {"stage": "await_duration", "specialization": specialization, "symptom_label": text.strip()}
        reply = f"Thanks for sharing that. How long have you had this {text.strip().lower()}?"
        return _result(reply, options=DURATION_OPTIONS), new_context

    # --- No recognizable intent at all ---
    reply = (
        "I can help you find the right specialist based on your symptoms, check doctor "
        "availability, look up your appointments, or answer basic hospital questions "
        "(like which departments we have). Could you tell me a bit more about what you need?"
    )
    return _result(reply), {"stage": "idle"}