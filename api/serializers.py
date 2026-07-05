from rest_framework import serializers

from .models import Doctor, Patient, PatientDoctorMapping


class PatientSerializer(serializers.ModelSerializer):
    created_by = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = Patient
        fields = (
            "id",
            "name",
            "age",
            "gender",
            "email",
            "phone",
            "address",
            "medical_history",
            "created_by",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_by", "created_at", "updated_at")

    def validate_age(self, value):
        if value <= 0 or value > 150:
            raise serializers.ValidationError(
                "Age must be between 1 and 150."
            )
        return value


class DoctorSerializer(serializers.ModelSerializer):
    created_by = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = Doctor
        fields = (
            "id",
            "name",
            "specialization",
            "email",
            "phone",
            "experience_years",
            "created_by",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_by", "created_at", "updated_at")


class PatientDoctorMappingSerializer(serializers.ModelSerializer):
    # Nested read-only detail for GET responses.
    patient_detail = PatientSerializer(source="patient", read_only=True)
    doctor_detail = DoctorSerializer(source="doctor", read_only=True)

    class Meta:
        model = PatientDoctorMapping
        fields = (
            "id",
            "patient",
            "doctor",
            "patient_detail",
            "doctor_detail",
            "notes",
            "created_by",
            "created_at",
        )
        read_only_fields = ("id", "created_by", "created_at")

    def validate_patient(self, value):
        """A user may only map patients they own."""
        request = self.context.get("request")
        if request and value.created_by_id != request.user.id:
            raise serializers.ValidationError(
                "You can only assign doctors to your own patients."
            )
        return value

    def validate(self, attrs):
        patient = attrs.get("patient")
        doctor = attrs.get("doctor")
        if (
            patient
            and doctor
            and PatientDoctorMapping.objects.filter(
                patient=patient, doctor=doctor
            ).exists()
        ):
            raise serializers.ValidationError(
                "This doctor is already assigned to this patient."
            )
        return attrs
