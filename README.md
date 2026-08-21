# CarePlus — Hospital Management System

A learner-friendly but realistically-structured Django Hospital Management
System: patients register, search doctors, book appointments, and talk to
an AI assistant that maps symptoms to the right specialization — never a
diagnosis.

> **Build status:** All 6 phases are implemented — auth, patient/doctor/
> department profiles, appointment booking with double-booking prevention,
> role-based dashboards with live stats, and the rule-based AI symptom
> assistant. See [Development Phases](#development-phases) below.

## Tech Stack

- **Backend:** Python 3.11+, Django 5
- **Database:** PostgreSQL
- **Frontend:** Django Templates, vanilla CSS/JS (no React)
- **API:** Django REST Framework (for chatbot + dynamic widgets)
- **Auth:** Django's built-in auth with a custom `User` model (role field)

## Project Structure

```
hospital_management/
├── manage.py
├── config/                 # settings, root urls, wsgi/asgi
├── apps/
│   ├── accounts/           # custom User model, login/register/logout
│   ├── patients/           # patient profiles, medical history
│   ├── doctors/            # doctor profiles, availability
│   ├── departments/        # hospital departments
│   ├── appointments/       # booking, status, history
│   ├── chatbot/            # AI symptom → specialization assistant
│   └── dashboard/          # role-based dashboard routing
├── templates/               # shared base templates
├── static/{css,js,images}/
├── media/
├── requirements.txt
├── .env.example
└── README.md
```

## Requirements

- Python 3.11+
- PostgreSQL 14+
- pip / virtualenv

## Setup

### 1. Create and activate a virtual environment

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment variables

```bash
cp .env.example .env
```

Edit `.env` and fill in real values:

| Variable | Purpose |
|---|---|
| `SECRET_KEY` | Django secret key (generate a long random string) |
| `DEBUG` | `True` for local dev, `False` in production |
| `ALLOWED_HOSTS` | Comma-separated hostnames |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | PostgreSQL connection |
| `AI_API_KEY`, `AI_API_URL` | Optional — external AI API for the chatbot. Leave blank to use the built-in rule-based fallback (added in Phase 5). |

Never commit `.env` — it's already in `.gitignore`.

### 4. Create the PostgreSQL database

```sql
CREATE DATABASE hospital_db;
CREATE USER hospital_user WITH PASSWORD 'change-this-password';
GRANT ALL PRIVILEGES ON DATABASE hospital_db TO hospital_user;
```

(Match these to whatever you put in `.env`.)

### 5. Run migrations

```bash
python manage.py makemigrations
python manage.py migrate
```

### 6. Create a superuser (admin)

```bash
python manage.py createsuperuser
```

This account gets `is_staff`/`is_superuser` from Django; set its `role`
to `ADMIN` in `/admin/` after creating it so it lands on the admin
dashboard too.

### 7. (Optional) Seed demo data

Populates departments, 8 demo doctors, and weekly availability slots so
you can try booking + the chatbot immediately:

```bash
python manage.py seed_demo_data
```

Demo doctor accounts are created with password `demopass123` (username
is their name, e.g. `rahul.sharma`).

### 8. Run the development server

```bash
python manage.py runserver
```

Visit `http://127.0.0.1:8000/`.

## Feature Summary

- **Accounts:** custom `User` model with `role` (PATIENT/DOCTOR/ADMIN),
  public self-registration (patients only), login by username or email,
  role-based post-login redirect.
- **Departments:** listing + detail pages, REST endpoint.
- **Doctors:** profiles, weekly `DoctorAvailability`, search/filter by
  name, specialization, department, fee, and "available today", REST
  endpoint with nested availability.
- **Patients:** editable profile (DOB, gender, blood group, emergency
  contact, etc.).
- **Appointments:** booking with server-side + database-level
  double-booking prevention (`UniqueConstraint` on doctor+date+time for
  non-cancelled appointments), upcoming/past views, cancellation,
  doctor-side status updates (Pending/Confirmed/Completed/Cancelled),
  strict privacy checks (a patient can only see their own appointments;
  a doctor only sees appointments assigned to them), REST endpoint
  scoped per-user.
- **Dashboards:** patient (upcoming appointment, quick actions, AI
  assistant entry point), doctor (today's queue), admin (live counts of
  patients/doctors/appointments/pending/completed pulled from the DB).
- **AI Chatbot:** rule-based symptom → specialization matcher
  (`apps/chatbot/services.py`) that always queries the real database for
  doctors/availability, never diagnoses, always disclaims, and flags an
  emergency-care warning for red-flag symptoms (chest pain, difficulty
  breathing, etc.). Handles FAQ-style intents too: "what departments do
  you have", "what's my next appointment", "I want to cancel my
  appointment". Falls back to a safe generic reply if anything errors,
  so the endpoint never 500s on the patient.
- **Security:** CSRF protection (Django default + explicit token in the
  chatbot's fetch call), password hashing via Django auth, ORM-only
  queries (no raw SQL), role checks on every sensitive view, object-level
  ownership checks on appointments.
- **Tests:** registration, login (username + email), default role,
  doctor/availability creation, appointment booking, duplicate-slot
  prevention, cancellation freeing the slot, appointment privacy
  (owner vs. intruder), chatbot specialization detection, emergency
  detection, no-diagnosis language check, and department FAQ.

## Development Phases (as built)

| Phase | Scope | Status |
|---|---|---|
| 1 | Project setup, PostgreSQL, env config, base templates, auth | ✅ Done |
| 2 | Patient system, doctor system, departments, profiles | ✅ Done |
| 3 | Doctor availability, appointment booking & management | ✅ Done |
| 4 | Patient / doctor / admin dashboards with real data | ✅ Done |
| 5 | AI chatbot: symptom → specialization → doctor → slots | ✅ Done |
| 6 | Validation, security hardening, tests, UI polish | ✅ Done |

## API Endpoints

```
GET  /api/departments/
GET  /api/departments/<id>/
GET  /api/doctors/
GET  /api/doctors/<id>/          (includes nested availability_slots)
GET  /api/doctors/?search=cardio
GET  /api/appointments/          (scoped to the logged-in user)
POST /api/appointments/
GET  /api/appointments/<id>/
POST /api/chatbot/               {"message": "...", "session_id": <optional>}
```

All endpoints use Django's session authentication, so log in via the web
UI first (or send the session cookie + CSRF token if calling directly).

## Notes on the AI Chatbot

- **Multi-turn conversation:** the chatbot now asks short follow-up
  questions with tappable quick-reply buttons instead of answering in one
  shot — e.g. "I have stomach pain" → "How long have you had this?"
  [Less than a day] [Few days] [More than a week] [Comes and goes] →
  "Any of these along with it?" [Nausea or vomiting] [Bloating or gas]
  [Fever] [None of these] → specialist suggestion + real doctors from the
  database. Conversation progress is stored on `ChatSession.context`
  (a `JSONField`), so **if you already ran `migrate` before this update,
  run `python manage.py makemigrations chatbot && python manage.py migrate`
  again** to add that field.
- The chatbot **never claims to diagnose**. It maps described symptoms to
  a *possible* relevant specialization using phrasing like "may be
  suitable for consultation with...", and always includes a disclaimer
  recommending professional consultation.
- Doctor names, availability, and appointment data always come straight
  from PostgreSQL via `apps/chatbot/services.py` — the AI logic never
  invents them.
- Red-flag symptoms (chest pain, difficulty breathing, severe bleeding,
  etc.) trigger an emergency-care warning ahead of any specialist
  suggestion, and this check runs first regardless of where the
  conversation currently is.
- It's implemented as a rule-based keyword + stage matcher by default
  (zero external dependencies, works offline). If you set `AI_API_KEY` /
  `AI_API_URL` in `.env`, you can extend `build_reply()` in
  `apps/chatbot/services.py` to call an external NLU service first,
  keeping this module as the safe fallback — the doctor/availability
  lookups and disclaimers stay the source of truth either way.

## Running Tests

```bash
python manage.py test
```

(Test suite is built out alongside each phase — Phase 1 has no
feature logic to test yet beyond the scaffolding.)
