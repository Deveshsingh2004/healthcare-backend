from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, status, viewsets
from rest_framework.response import Response

from .models import Doctor, Patient, PatientDoctorMapping
from .serializers import (
    DoctorSerializer,
    PatientDoctorMappingSerializer,
    PatientSerializer,
)


class PatientViewSet(viewsets.ModelViewSet):
    """CRUD for patients. Each user only sees the patients they created."""

    serializer_class = PatientSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Patient.objects.filter(created_by=self.request.user)

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class DoctorViewSet(viewsets.ModelViewSet):
    """CRUD for doctors. Doctors are readable by any authenticated user."""

    queryset = Doctor.objects.all()
    serializer_class = DoctorSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class MappingListCreateView(generics.ListCreateAPIView):
    """GET /api/mappings/  -> list all mappings for the current user.
    POST /api/mappings/ -> assign a doctor to a patient.
    """

    serializer_class = PatientDoctorMappingSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return PatientDoctorMapping.objects.filter(
            created_by=self.request.user
        ).select_related("patient", "doctor")

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class MappingDetailView(generics.GenericAPIView):
    """Handles the shared /api/mappings/<pk>/ path.

    - GET treats <pk> as a patient id and returns that patient's doctors.
    - DELETE treats <pk> as a mapping id and removes that mapping.
    """

    serializer_class = PatientDoctorMappingSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        patient = get_object_or_404(
            Patient, pk=pk, created_by=request.user
        )
        mappings = PatientDoctorMapping.objects.filter(
            patient=patient
        ).select_related("patient", "doctor")
        serializer = self.get_serializer(mappings, many=True)
        return Response(serializer.data)

    def delete(self, request, pk):
        mapping = get_object_or_404(
            PatientDoctorMapping, pk=pk, created_by=request.user
        )
        mapping.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
