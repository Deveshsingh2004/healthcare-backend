from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Doctor, Patient, PatientDoctorMapping

User = get_user_model()


class AuthTests(APITestCase):
    def test_register_success(self):
        resp = self.client.post(
            "/api/auth/register/",
            {"name": "Alice", "email": "alice@example.com", "password": "StrongPass123"},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertTrue(User.objects.filter(email="alice@example.com").exists())

    def test_register_duplicate_email(self):
        User.objects.create_user("bob@example.com", "Bob", "StrongPass123")
        resp = self.client.post(
            "/api/auth/register/",
            {"name": "Bob2", "email": "bob@example.com", "password": "StrongPass123"},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_register_weak_password(self):
        resp = self.client.post(
            "/api/auth/register/",
            {"name": "Weak", "email": "weak@example.com", "password": "123"},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_login_returns_tokens(self):
        User.objects.create_user("carol@example.com", "Carol", "StrongPass123")
        resp = self.client.post(
            "/api/auth/login/",
            {"email": "carol@example.com", "password": "StrongPass123"},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertIn("access", resp.data)
        self.assertIn("refresh", resp.data)

    def test_login_wrong_password(self):
        User.objects.create_user("dan@example.com", "Dan", "StrongPass123")
        resp = self.client.post(
            "/api/auth/login/",
            {"email": "dan@example.com", "password": "wrong"},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)


class AuthenticatedTestCase(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            "user1@example.com", "User One", "StrongPass123"
        )
        self.other = User.objects.create_user(
            "user2@example.com", "User Two", "StrongPass123"
        )
        self.client.force_authenticate(user=self.user)


class PatientTests(AuthenticatedTestCase):
    def _create_patient(self, name="John Doe"):
        return Patient.objects.create(
            created_by=self.user, name=name, age=30, gender="male"
        )

    def test_requires_auth(self):
        self.client.force_authenticate(user=None)
        resp = self.client.get("/api/patients/")
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_create_patient(self):
        resp = self.client.post(
            "/api/patients/",
            {"name": "Jane", "age": 28, "gender": "female"},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resp.data["created_by"], self.user.id)

    def test_invalid_age_rejected(self):
        resp = self.client.post(
            "/api/patients/",
            {"name": "Bad", "age": 0, "gender": "male"},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_list_only_own_patients(self):
        self._create_patient("Mine")
        Patient.objects.create(
            created_by=self.other, name="Theirs", age=40, gender="male"
        )
        resp = self.client.get("/api/patients/")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        names = [p["name"] for p in resp.data]
        self.assertIn("Mine", names)
        self.assertNotIn("Theirs", names)

    def test_retrieve_update_delete(self):
        patient = self._create_patient()
        detail = f"/api/patients/{patient.id}/"

        resp = self.client.get(detail)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

        resp = self.client.put(
            detail,
            {"name": "John Updated", "age": 31, "gender": "male"},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["name"], "John Updated")

        resp = self.client.delete(detail)
        self.assertEqual(resp.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Patient.objects.filter(id=patient.id).exists())

    def test_cannot_access_others_patient(self):
        other_patient = Patient.objects.create(
            created_by=self.other, name="Secret", age=50, gender="male"
        )
        resp = self.client.get(f"/api/patients/{other_patient.id}/")
        self.assertEqual(resp.status_code, status.HTTP_404_NOT_FOUND)


class DoctorTests(AuthenticatedTestCase):
    def _create_doctor(self, name="Dr. Smith"):
        return Doctor.objects.create(
            created_by=self.user, name=name, specialization="Cardiology"
        )

    def test_create_and_list(self):
        resp = self.client.post(
            "/api/doctors/",
            {"name": "Dr. Who", "specialization": "Neurology", "experience_years": 10},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)

        resp = self.client.get("/api/doctors/")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resp.data), 1)

    def test_doctors_visible_across_users(self):
        Doctor.objects.create(
            created_by=self.other, name="Dr. Other", specialization="ENT"
        )
        resp = self.client.get("/api/doctors/")
        self.assertEqual(len(resp.data), 1)

    def test_retrieve_update_delete(self):
        doctor = self._create_doctor()
        detail = f"/api/doctors/{doctor.id}/"

        resp = self.client.get(detail)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

        resp = self.client.put(
            detail,
            {"name": "Dr. Smith", "specialization": "Oncology"},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["specialization"], "Oncology")

        resp = self.client.delete(detail)
        self.assertEqual(resp.status_code, status.HTTP_204_NO_CONTENT)


class MappingTests(AuthenticatedTestCase):
    def setUp(self):
        super().setUp()
        self.patient = Patient.objects.create(
            created_by=self.user, name="Pat", age=30, gender="male"
        )
        self.doctor = Doctor.objects.create(
            created_by=self.user, name="Doc", specialization="General"
        )

    def test_create_mapping(self):
        resp = self.client.post(
            "/api/mappings/",
            {"patient": self.patient.id, "doctor": self.doctor.id},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)

    def test_duplicate_mapping_rejected(self):
        PatientDoctorMapping.objects.create(
            patient=self.patient, doctor=self.doctor, created_by=self.user
        )
        resp = self.client.post(
            "/api/mappings/",
            {"patient": self.patient.id, "doctor": self.doctor.id},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_cannot_map_others_patient(self):
        other_patient = Patient.objects.create(
            created_by=self.other, name="OtherPat", age=20, gender="male"
        )
        resp = self.client.post(
            "/api/mappings/",
            {"patient": other_patient.id, "doctor": self.doctor.id},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_list_mappings(self):
        PatientDoctorMapping.objects.create(
            patient=self.patient, doctor=self.doctor, created_by=self.user
        )
        resp = self.client.get("/api/mappings/")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resp.data), 1)

    def test_get_mappings_for_patient(self):
        PatientDoctorMapping.objects.create(
            patient=self.patient, doctor=self.doctor, created_by=self.user
        )
        resp = self.client.get(f"/api/mappings/{self.patient.id}/")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resp.data), 1)
        self.assertEqual(resp.data[0]["doctor"], self.doctor.id)

    def test_delete_mapping(self):
        mapping = PatientDoctorMapping.objects.create(
            patient=self.patient, doctor=self.doctor, created_by=self.user
        )
        resp = self.client.delete(f"/api/mappings/{mapping.id}/")
        self.assertEqual(resp.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(
            PatientDoctorMapping.objects.filter(id=mapping.id).exists()
        )
