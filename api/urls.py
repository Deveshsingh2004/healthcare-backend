from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import (
    DoctorViewSet,
    MappingDetailView,
    MappingListCreateView,
    PatientViewSet,
)

router = DefaultRouter()
router.register(r"patients", PatientViewSet, basename="patient")
router.register(r"doctors", DoctorViewSet, basename="doctor")

urlpatterns = [
    path("mappings/", MappingListCreateView.as_view(), name="mapping-list"),
    path(
        "mappings/<int:pk>/",
        MappingDetailView.as_view(),
        name="mapping-detail",
    ),
]

urlpatterns += router.urls
