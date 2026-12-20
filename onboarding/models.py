import uuid
from django.db import models


class Role(models.TextChoices):
    CUSTOMER = "CUSTOMER", "Customer"
    TAILOR = "TAILOR", "Home-Based Women Tailor"


class Locality(models.TextChoices):
    JOHAR_TOWN = "JOHAR_TOWN", "Johar Town"
    WAPDA_TOWN = "WAPDA_TOWN", "Wapda Town"
    OUT_OF_PILOT = "OUT_OF_PILOT", "Outside Pilot Area"


class VerificationStatus(models.TextChoices):
    PENDING = "PENDING", "Pending"
    SELFIE_CAPTURED = "SELFIE_CAPTURED", "Selfie Captured"
    VERIFIED = "VERIFIED", "Verified"


class UserAccount(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    phone_or_email = models.CharField(max_length=255, unique=True)
    password_hash = models.CharField(max_length=128)
    role = models.CharField(max_length=20, choices=Role.choices)
    consent_accepted_at = models.DateTimeField(null=True, blank=True)
    verification_status = models.CharField(
        max_length=20,
        choices=VerificationStatus.choices,
        default=VerificationStatus.PENDING,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def is_authenticated(self):
        return True

    @property
    def is_anonymous(self):
        return False


class LocationRecord(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        UserAccount,
        on_delete=models.CASCADE,
        related_name="location_record",
    )
    area_name = models.CharField(
        max_length=20,
        choices=Locality.choices,
        default=Locality.OUT_OF_PILOT,
    )
    is_within_pilot_area = models.BooleanField(default=False)
    masked_address_label = models.CharField(max_length=120, blank=True)
    fetched_at = models.DateTimeField(auto_now_add=True)


class SelfieOnboarding(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        UserAccount,
        on_delete=models.CASCADE,
        related_name="selfie_onboarding",
    )
    selfie_key = models.CharField(max_length=512)
    captured_at = models.DateTimeField(auto_now_add=True)