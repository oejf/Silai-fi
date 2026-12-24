from rest_framework import serializers
from .models import (
    Locality,
    Role,
    StitchingRequest,
    TailorProfile,
    UserAccount,
)


class RegisterSerializer(serializers.Serializer):
    phone_or_email = serializers.CharField(max_length=255)
    password = serializers.CharField(max_length=255, write_only=True)
    role = serializers.ChoiceField(choices=Role.choices)
    consent_accepted = serializers.BooleanField()
    latitude = serializers.FloatField()
    longitude = serializers.FloatField()
    street_address = serializers.CharField(required=False, allow_blank=True, write_only=True)

    def validate_role(self, value):
        if value not in (Role.CUSTOMER, Role.TAILOR):
            raise serializers.ValidationError("Only customer and tailor accounts may register publicly.")
        return value

    def validate_consent_accepted(self, value):
        if not value:
            raise serializers.ValidationError("Explicit privacy consent is required.")
        return value

    def validate_phone_or_email(self, value):
        if UserAccount.objects.filter(phone_or_email=value).exists():
            raise serializers.ValidationError("An account with this contact already exists.")
        return value


class LoginSerializer(serializers.Serializer):
    phone_or_email = serializers.CharField(max_length=255)
    password = serializers.CharField(max_length=255, write_only=True)
    required_role = serializers.CharField(required=False)


class SelfieUploadSerializer(serializers.Serializer):
    selfie = serializers.ImageField()


class ProfileSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=120)
    area_name = serializers.ChoiceField(choices=Locality.choices)
    profile_photo = serializers.ImageField(required=False, write_only=True)


class LanguageSerializer(serializers.Serializer):
    preferred_language = serializers.ChoiceField(choices=(("en", "English"), ("ur", "Urdu")))


class KycUploadSerializer(serializers.Serializer):
    cnic_front = serializers.ImageField()
    cnic_back = serializers.ImageField()
    selfie = serializers.ImageField()


class VerificationDecisionSerializer(serializers.Serializer):
    approved = serializers.BooleanField()
    reason = serializers.CharField(required=False, allow_blank=True)

    def validate(self, attrs):
        if not attrs["approved"] and not attrs.get("reason", "").strip():
            raise serializers.ValidationError({"reason": "A rejection reason is required."})
        return attrs


class TailorProfileSerializer(serializers.Serializer):
    experience_years = serializers.IntegerField(min_value=0)
    specialties = serializers.ListField(
        child=serializers.CharField(max_length=100),
        allow_empty=False,
    )
    area_name = serializers.ChoiceField(choices=Locality.choices)


class StitchingRequestSerializer(serializers.ModelSerializer):
    tailor = serializers.PrimaryKeyRelatedField(queryset=UserAccount.objects.all())

    class Meta:
        model = StitchingRequest
        fields = (
            "id",
            "tailor",
            "garment_type",
            "fabric_details",
            "style_notes",
            "measurements",
            "deadline",
            "budget",
            "status",
            "created_at",
        )
        read_only_fields = ("id", "status", "created_at")