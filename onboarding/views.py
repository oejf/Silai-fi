import uuid
from django.core.files.storage import default_storage
from django.db import transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import (
    Locality,
    LocationRecord,
    SelfieOnboarding,
    UserAccount,
    VerificationStatus,
)
from .serializers import LoginSerializer, RegisterSerializer, SelfieUploadSerializer


def resolve_pilot_location(latitude: float, longitude: float) -> tuple[str, bool, str]:
    if 31.4550 <= latitude <= 31.4850 and 74.2550 <= longitude <= 74.3000:
        return Locality.JOHAR_TOWN, True, "Johar Town, Lahore"

    if 31.4250 <= latitude < 31.4550 and 74.2450 <= longitude <= 74.2850:
        return Locality.WAPDA_TOWN, True, "Wapda Town, Lahore"

    return Locality.OUT_OF_PILOT, False, "Outside Pilot Area, Lahore"


class RegisterView(APIView):
    @transaction.atomic
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        area_name, is_pilot, masked_label = resolve_pilot_location(
            data["latitude"], data["longitude"]
        )

        user = UserAccount.objects.create(
            phone_or_email=data["phone_or_email"],
            password_credential=data["password"],
            role=data["role"],
            consent_accepted_at=timezone.now(),
        )

        LocationRecord.objects.create(
            user=user,
            area_name=area_name,
            is_within_pilot_area=is_pilot,
            masked_address_label=masked_label,
        )

        return Response(
            {
                "user_id": str(user.id),
                "role": user.role,
                "verification_status": user.verification_status,
                "area_name": area_name,
                "is_within_pilot_area": is_pilot,
                "masked_address_label": masked_label,
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        user = UserAccount.objects.filter(
            phone_or_email=data["phone_or_email"],
            password_credential=data["password"],
        ).first()

        if not user:
            return Response(
                {"detail": "Invalid credentials."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        return Response(
            {
                "user_id": str(user.id),
                "role": user.role,
                "verification_status": user.verification_status,
            },
            status=status.HTTP_200_OK,
        )


class SelfieUploadView(APIView):
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        serializer = SelfieUploadSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        user = UserAccount.objects.filter(id=data["user_id"]).first()
        if not user:
            return Response(
                {"detail": "User not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        selfie_file = data["selfie"]
        storage_path = f"selfies/{user.id}_{uuid.uuid4().hex}_{selfie_file.name}"
        saved_key = default_storage.save(storage_path, selfie_file)

        SelfieOnboarding.objects.update_or_create(
            user=user,
            defaults={"selfie_key": saved_key},
        )
        user.verification_status = VerificationStatus.SELFIE_CAPTURED
        user.save(update_fields=["verification_status"])

        return Response(
            {
                "user_id": str(user.id),
                "verification_status": user.verification_status,
                "selfie_key": saved_key,
            },
            status=status.HTTP_200_OK,
        )