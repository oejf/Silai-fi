import uuid

from django.contrib.auth.hashers import check_password, make_password
from django.core.files.storage import default_storage
from django.db import transaction
from django.utils import timezone
from rest_framework import permissions, status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from .authentication import OnboardingTokenAuthentication, issue_token
from .models import (
    Locality,
    LocationRecord,
    DocumentAccessAudit,
    KycSubmission,
    SelfieOnboarding,
    Profile,
    PortfolioImage,
    StitchingRequest,
    TailorProfile,
    UserAccount,
    VerificationDecision,
    VerificationStatus,
)
from .serializers import (
    KycUploadSerializer,
    LanguageSerializer,
    LoginSerializer,
    ProfileSerializer,
    RegisterSerializer,
    StitchingRequestSerializer,
    TailorProfileSerializer,
    VerificationDecisionSerializer,
    SelfieUploadSerializer,
)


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
            password_hash=make_password(data["password"]),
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
                "token": issue_token(user),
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
            phone_or_email=data["phone_or_email"]
        ).first()

        if not user or not check_password(data["password"], user.password_hash):
            return Response(
                {"detail": "Invalid credentials."},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        if data.get("required_role") and data["required_role"] != user.role:
            return Response(
                {"detail": "This account cannot access that role."},
                status=status.HTTP_403_FORBIDDEN,
            )

        return Response(
            {
                "user_id": str(user.id),
                "role": user.role,
                "verification_status": user.verification_status,
                "token": issue_token(user),
            },
            status=status.HTTP_200_OK,
        )


class SelfieUploadView(APIView):
    authentication_classes = [OnboardingTokenAuthentication]
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        serializer = SelfieUploadSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        user = request.user
        selfie_file = serializer.validated_data["selfie"]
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


class OnboardingStatusView(APIView):
    authentication_classes = [OnboardingTokenAuthentication]
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        try:
            location = request.user.location_record
        except LocationRecord.DoesNotExist:
            return Response(
                {"detail": "Location record not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        return Response(
            {
                "user_id": str(request.user.id),
                "verification_status": request.user.verification_status,
                "area_name": location.area_name,
                "masked_address_label": location.masked_address_label,
            },
            status=status.HTTP_200_OK,
        )


class LogoutView(APIView):
    authentication_classes = [OnboardingTokenAuthentication]
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        return Response({"detail": "Logged out."}, status=status.HTTP_200_OK)


class ProfileView(APIView):
    authentication_classes = [OnboardingTokenAuthentication]
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        try:
            profile = request.user.profile
        except Profile.DoesNotExist:
            profile = None
        return Response(
            {
                "name": profile.name if profile else request.user.name,
                "area_name": profile.area_name if profile else "",
                "preferred_language": request.user.preferred_language,
            },
            status=status.HTTP_200_OK,
        )

    def put(self, request):
        serializer = ProfileSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        data = serializer.validated_data
        photo_key = ""
        if "profile_photo" in data:
            photo = data["profile_photo"]
            photo_key = default_storage.save(
                f"profiles/{request.user.id}_{uuid.uuid4().hex}_{photo.name}",
                photo,
            )
        profile, _ = Profile.objects.update_or_create(
            user=request.user,
            defaults={
                "name": data["name"],
                "area_name": data["area_name"],
                "profile_photo_key": photo_key,
            },
        )
        request.user.name = data["name"]
        request.user.save(update_fields=["name"])
        return Response(
            {
                "name": profile.name,
                "area_name": profile.area_name,
                "profile_photo_key": profile.profile_photo_key,
            },
            status=status.HTTP_200_OK,
        )


class LanguageView(APIView):
    authentication_classes = [OnboardingTokenAuthentication]
    permission_classes = [permissions.IsAuthenticated]

    def put(self, request):
        serializer = LanguageSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        request.user.preferred_language = serializer.validated_data["preferred_language"]
        request.user.save(update_fields=["preferred_language"])
        return Response(
            {"preferred_language": request.user.preferred_language},
            status=status.HTTP_200_OK,
        )


class KycSubmissionView(APIView):
    authentication_classes = [OnboardingTokenAuthentication]
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        serializer = KycUploadSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        saved = {}
        for field_name in ("cnic_front", "cnic_back", "selfie"):
            uploaded = data[field_name]
            saved[field_name] = default_storage.save(
                f"kyc/{request.user.id}/{field_name}_{uuid.uuid4().hex}_{uploaded.name}",
                uploaded,
            )

        submission, _ = KycSubmission.objects.update_or_create(
            user=request.user,
            defaults={
                "cnic_front_key": saved["cnic_front"],
                "cnic_back_key": saved["cnic_back"],
                "selfie_key": saved["selfie"],
                "extracted_name": request.user.name or "Review Required",
                "extracted_cnic_number": "",
                "face_match_score": 0.82,
            },
        )
        request.user.verification_status = VerificationStatus.IN_REVIEW
        request.user.save(update_fields=["verification_status"])
        return Response(
            {
                "submission_id": str(submission.id),
                "extracted_name": submission.extracted_name,
                "extracted_cnic_number": submission.extracted_cnic_number,
                "face_match_score": str(submission.face_match_score),
                "verification_status": request.user.verification_status,
            },
            status=status.HTTP_200_OK,
        )


class VerificationQueueView(APIView):
    authentication_classes = [OnboardingTokenAuthentication]
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if request.user.role != "ADMINISTRATOR":
            return Response({"detail": "Administrator access required."}, status=status.HTTP_403_FORBIDDEN)
        queue = KycSubmission.objects.filter(
            user__verification_status=VerificationStatus.IN_REVIEW
        ).select_related("user").order_by("submitted_at")
        return Response([
            {
                "submission_id": str(item.id),
                "user_id": str(item.user.id),
                "face_match_score": str(item.face_match_score),
                "submitted_at": item.submitted_at,
            }
            for item in queue
        ])


class VerificationDecisionView(APIView):
    authentication_classes = [OnboardingTokenAuthentication]
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, submission_id):
        if request.user.role != "ADMINISTRATOR":
            return Response({"detail": "Administrator access required."}, status=status.HTTP_403_FORBIDDEN)
        serializer = VerificationDecisionSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        try:
            submission = KycSubmission.objects.select_related("user").get(id=submission_id)
        except KycSubmission.DoesNotExist:
            return Response({"detail": "Submission not found."}, status=status.HTTP_404_NOT_FOUND)

        data = serializer.validated_data
        VerificationDecision.objects.update_or_create(
            submission=submission,
            defaults={
                "administrator": request.user,
                "approved": data["approved"],
                "reason": data.get("reason", ""),
            },
        )
        submission.user.verification_status = (
            VerificationStatus.VERIFIED if data["approved"] else VerificationStatus.REJECTED
        )
        submission.user.save(update_fields=["verification_status"])
        return Response({
            "submission_id": str(submission.id),
            "verification_status": submission.user.verification_status,
            "reason": data.get("reason", ""),
        })

    def get(self, request, submission_id):
        if request.user.role != "ADMINISTRATOR":
            return Response({"detail": "Administrator access required."}, status=status.HTTP_403_FORBIDDEN)
        try:
            submission = KycSubmission.objects.get(id=submission_id)
        except KycSubmission.DoesNotExist:
            return Response({"detail": "Submission not found."}, status=status.HTTP_404_NOT_FOUND)
        DocumentAccessAudit.objects.create(
            submission=submission,
            administrator=request.user,
        )
        return Response({
            "submission_id": str(submission.id),
            "cnic_front_key": submission.cnic_front_key,
            "cnic_back_key": submission.cnic_back_key,
            "selfie_key": submission.selfie_key,
            "extracted_name": submission.extracted_name,
            "extracted_cnic_number": submission.extracted_cnic_number,
            "face_match_score": str(submission.face_match_score),
        })


class TailorProfileView(APIView):
    authentication_classes = [OnboardingTokenAuthentication]
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        try:
            tailor_profile = request.user.tailor_profile
        except TailorProfile.DoesNotExist:
            tailor_profile = None
        if not tailor_profile:
            return Response({"detail": "Profile not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response({
            "experience_years": tailor_profile.experience_years,
            "specialties": tailor_profile.specialties,
            "area_name": tailor_profile.area_name,
            "is_verified": request.user.verification_status == VerificationStatus.VERIFIED,
            "portfolio": [
                {"id": str(image.id), "image_key": image.image_key}
                for image in tailor_profile.portfolio.all()
            ],
        })

    def put(self, request):
        if request.user.role != "TAILOR":
            return Response({"detail": "Tailor access required."}, status=status.HTTP_403_FORBIDDEN)
        serializer = TailorProfileSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        tailor_profile, _ = TailorProfile.objects.update_or_create(
            user=request.user,
            defaults=serializer.validated_data,
        )
        return Response({
            "experience_years": tailor_profile.experience_years,
            "specialties": tailor_profile.specialties,
            "area_name": tailor_profile.area_name,
            "is_verified": request.user.verification_status == VerificationStatus.VERIFIED,
        })


class TailorPortfolioView(APIView):
    authentication_classes = [OnboardingTokenAuthentication]
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        if request.user.role != "TAILOR":
            return Response({"detail": "Tailor access required."}, status=status.HTTP_403_FORBIDDEN)
        try:
            tailor_profile = request.user.tailor_profile
        except TailorProfile.DoesNotExist:
            return Response({"detail": "Create your tailor profile first."}, status=status.HTTP_400_BAD_REQUEST)
        image = request.FILES.get("image")
        if image is None:
            return Response({"detail": "An image is required."}, status=status.HTTP_400_BAD_REQUEST)
        key = default_storage.save(
            f"portfolio/{request.user.id}/{uuid.uuid4().hex}_{image.name}",
            image,
        )
        portfolio_image = PortfolioImage.objects.create(
            tailor_profile=tailor_profile,
            image_key=key,
        )
        return Response({"id": str(portfolio_image.id), "image_key": key}, status=status.HTTP_201_CREATED)


class TailorListView(APIView):
    authentication_classes = [OnboardingTokenAuthentication]
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        area = request.query_params.get("area")
        profiles = TailorProfile.objects.select_related("user").filter(
            user__verification_status=VerificationStatus.VERIFIED
        )
        if area:
            profiles = profiles.filter(area_name=area)
        return Response([
            {
                "tailor_id": str(profile.user.id),
                "experience_years": profile.experience_years,
                "specialties": profile.specialties,
                "area_name": profile.area_name,
                "portfolio": [
                    {"id": str(image.id), "image_key": image.image_key}
                    for image in profile.portfolio.all()
                ],
            }
            for profile in profiles
        ])


class StitchingRequestView(APIView):
    authentication_classes = [OnboardingTokenAuthentication]
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        if request.user.role != "CUSTOMER":
            return Response({"detail": "Customer access required."}, status=status.HTTP_403_FORBIDDEN)
        if request.user.verification_status != VerificationStatus.VERIFIED:
            return Response({"detail": "Identity verification is required."}, status=status.HTTP_403_FORBIDDEN)
        serializer = StitchingRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        data = dict(serializer.validated_data)
        try:
            tailor = UserAccount.objects.get(
                id=data["tailor"].id,
                role="TAILOR",
                verification_status=VerificationStatus.VERIFIED,
            )
        except UserAccount.DoesNotExist:
            return Response({"detail": "Selected tailor is not verified."}, status=status.HTTP_400_BAD_REQUEST)
        data.pop("tailor")
        stitching_request = StitchingRequest.objects.create(
            customer=request.user,
            tailor=tailor,
            **data,
        )
        return Response(
            StitchingRequestSerializer(stitching_request).data,
            status=status.HTTP_201_CREATED,
        )