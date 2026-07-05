# Healthcare Backend API

A backend system for a healthcare application built with **Django**, **Django REST Framework (DRF)**, and **PostgreSQL**. It provides secure user registration/login with **JWT authentication** and RESTful APIs to manage patients, doctors, and patient-doctor mappings.

## Features

- JWT authentication (`djangorestframework-simplejwt`) with register / login / token-refresh.
- Custom email-based user model.
- Full CRUD for **Patients** (scoped to the authenticated owner).
- Full CRUD for **Doctors** (shared across authenticated users).
- **Patient-Doctor mapping** management.
- PostgreSQL via the Django ORM.
- Environment-variable driven configuration (`.env`).
- Input validation, ownership checks, and consistent JSON error responses.
- Automated test suite covering every endpoint.

## Tech Stack

| Component        | Technology                        |
| ---------------- | --------------------------------- |
| Language         | Python 3.10+                      |
| Framework        | Django 5.1, Django REST Framework |
| Auth             | djangorestframework-simplejwt     |
| Database         | PostgreSQL 16                     |
| Config           | python-dotenv, dj-database-url    |

## Project Structure

```
healthcare/          # Django project (settings, root urls, wsgi/asgi)
accounts/            # Custom user model, auth serializers & views
api/                 # Patient, Doctor, Mapping models/serializers/views/tests
docker-compose.yml   # PostgreSQL service for local development
.env.example         # Sample environment variables
requirements.txt     # Python dependencies
manage.py
```

## Setup Instructions

### 1. Clone and create a virtual environment

```bash
git clone <your-repo-url>
cd <repo>
python -m venv venv
# Windows
venv\Scripts\activate
# macOS / Linux
source venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment variables

```bash
cp .env.example .env   # Windows: copy .env.example .env
```

Edit `.env` and set a secret key and your PostgreSQL credentials.

### 4. Start PostgreSQL

Using Docker (recommended):

```bash
docker compose up -d
```

Or point the `.env` `POSTGRES_*` variables at an existing PostgreSQL instance.

### 5. Run migrations

```bash
python manage.py migrate
```

### 6. (Optional) Create an admin user

```bash
python manage.py createsuperuser
```

### 7. Run the development server

```bash
python manage.py runserver
```

The API is now available at `http://127.0.0.1:8000/`.

### 8. Run the tests

```bash
python manage.py test
```

## API Reference

Base URL: `http://127.0.0.1:8000`

All protected endpoints require the header:
`Authorization: Bearer <access_token>`

### Authentication

| Method | Endpoint              | Description                        | Auth |
| ------ | --------------------- | ---------------------------------- | ---- |
| POST   | `/api/auth/register/` | Register a new user                | No   |
| POST   | `/api/auth/login/`    | Log in, returns access + refresh   | No   |
| POST   | `/api/auth/refresh/`  | Refresh an access token            | No   |

**Register** — request body:

```json
{ "name": "Demo User", "email": "demo@example.com", "password": "StrongPass123" }
```

**Login** — request body:

```json
{ "email": "demo@example.com", "password": "StrongPass123" }
```

Response:

```json
{
  "refresh": "<token>",
  "access": "<token>",
  "user": { "id": 1, "name": "Demo User", "email": "demo@example.com" }
}
```

### Patients (authenticated)

| Method | Endpoint              | Description                                     |
| ------ | --------------------- | ----------------------------------------------- |
| POST   | `/api/patients/`      | Create a patient (owned by the current user)    |
| GET    | `/api/patients/`      | List the current user's patients                |
| GET    | `/api/patients/<id>/` | Retrieve a specific patient                     |
| PUT    | `/api/patients/<id>/` | Update a patient                                |
| DELETE | `/api/patients/<id>/` | Delete a patient                                |

Body:

```json
{ "name": "Jane Roe", "age": 29, "gender": "female", "phone": "555-1234", "address": "", "medical_history": "" }
```

### Doctors (authenticated)

| Method | Endpoint             | Description                 |
| ------ | -------------------- | --------------------------- |
| POST   | `/api/doctors/`      | Create a doctor             |
| GET    | `/api/doctors/`      | List all doctors            |
| GET    | `/api/doctors/<id>/` | Retrieve a specific doctor  |
| PUT    | `/api/doctors/<id>/` | Update a doctor             |
| DELETE | `/api/doctors/<id>/` | Delete a doctor             |

Body:

```json
{ "name": "Gregory House", "specialization": "Diagnostics", "experience_years": 15 }
```

### Patient-Doctor Mappings (authenticated)

| Method | Endpoint                      | Description                                   |
| ------ | ----------------------------- | --------------------------------------------- |
| POST   | `/api/mappings/`              | Assign a doctor to a patient                  |
| GET    | `/api/mappings/`              | List all mappings for the current user        |
| GET    | `/api/mappings/<patient_id>/` | List all doctors assigned to a given patient  |
| DELETE | `/api/mappings/<id>/`         | Remove a mapping                              |

Body:

```json
{ "patient": 1, "doctor": 1, "notes": "Initial consult" }
```

## Error Handling

Errors are returned in a consistent envelope with the appropriate HTTP status code:

```json
{ "success": false, "errors": { "detail": "Authentication credentials were not provided." } }
```

## Notes

- Patients are private to the user who created them; doctors are shared.
- A patient can only be mapped to a given doctor once (enforced by a unique constraint).
- Never commit your real `.env`; use `.env.example` as a template.
