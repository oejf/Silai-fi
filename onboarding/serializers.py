from rest_framework import serializers
from .models import Role, UserAccount


class RegisterSerializer(serializers.Serializer):
    phone_or_email = serializers.CharField(max_length=255)
    password = serializers.CharField(max_length=255, write_only=True)
    role = serializers.ChoiceField(choices=Role.choices)
    consent_accepted = serializers.BooleanField()
    latitude = serializers.FloatField()
    longitude = serializers.FloatField()
    street_address = serializers.CharField(required=False, allow_blank=True, write_only=True)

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


class SelfieUploadSerializer(serializers.Serializer):
    user_id = serializers.UUIDField()
    selfie = serializers.ImageField()