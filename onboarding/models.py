import uuid
from django.db import models


class Role(models.TextChoices):
    CUSTOMER = "CUSTOMER", "Customer"
    TAILOR = "TAILOR", "Home-Based Women Tailor"
    ADMINISTRATOR = "ADMINISTRATOR", "Administrator"


class Locality(models.TextChoices):
    JOHAR_TOWN = "JOHAR_TOWN", "Johar Town"
    WAPDA_TOWN = "WAPDA_TOWN", "Wapda Town"
    OUT_OF_PILOT = "OUT_OF_PILOT", "Outside Pilot Area"


class VerificationStatus(models.TextChoices):
    PENDING = "PENDING", "Pending"
    SELFIE_CAPTURED = "SELFIE_CAPTURED", "Selfie Captured"
    IN_REVIEW = "IN_REVIEW", "In Review"
    REJECTED = "REJECTED", "Rejected"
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
    name = models.CharField(max_length=120, blank=True)
    preferred_language = models.CharField(
        max_length=5,
        choices=(("en", "English"), ("ur", "Urdu")),
        default="en",
    )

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


class Profile(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        UserAccount,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    name = models.CharField(max_length=120)
    area_name = models.CharField(max_length=20, choices=Locality.choices)
    profile_photo_key = models.CharField(max_length=512, blank=True)
    updated_at = models.DateTimeField(auto_now=True)


class KycSubmission(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        UserAccount,
        on_delete=models.CASCADE,
        related_name="kyc_submission",
    )
    cnic_front_key = models.CharField(max_length=512)
    cnic_back_key = models.CharField(max_length=512)
    selfie_key = models.CharField(max_length=512)
    extracted_name = models.CharField(max_length=120, blank=True)
    extracted_cnic_number = models.CharField(max_length=20, blank=True)
    face_match_score = models.DecimalField(
        max_digits=5,
        decimal_places=4,
        null=True,
        blank=True,
    )
    submitted_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class VerificationDecision(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    submission = models.OneToOneField(
        KycSubmission,
        on_delete=models.CASCADE,
        related_name="decision",
    )
    administrator = models.ForeignKey(
        UserAccount,
        on_delete=models.PROTECT,
        related_name="verification_decisions",
    )
    approved = models.BooleanField()
    reason = models.TextField(blank=True)
    decided_at = models.DateTimeField(auto_now=True)


class DocumentAccessAudit(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    submission = models.ForeignKey(
        KycSubmission,
        on_delete=models.CASCADE,
        related_name="access_audits",
    )
    administrator = models.ForeignKey(
        UserAccount,
        on_delete=models.PROTECT,
        related_name="document_accesses",
    )
    accessed_at = models.DateTimeField(auto_now_add=True)


class TailorProfile(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        UserAccount,
        on_delete=models.CASCADE,
        related_name="tailor_profile",
    )
    experience_years = models.PositiveIntegerField(default=0)
    specialties = models.JSONField(default=list)
    area_name = models.CharField(max_length=20, choices=Locality.choices)
    updated_at = models.DateTimeField(auto_now=True)


class PortfolioImage(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tailor_profile = models.ForeignKey(
        TailorProfile,
        on_delete=models.CASCADE,
        related_name="portfolio",
    )
    image_key = models.CharField(max_length=512)
    uploaded_at = models.DateTimeField(auto_now_add=True)


class StitchingRequest(models.Model):
    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        CANCELLED = "CANCELLED", "Cancelled"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    customer = models.ForeignKey(
        UserAccount,
        on_delete=models.CASCADE,
        related_name="stitching_requests",
    )
    tailor = models.ForeignKey(
        UserAccount,
        on_delete=models.CASCADE,
        related_name="received_requests",
    )
    garment_type = models.CharField(max_length=100)
    fabric_details = models.CharField(max_length=500)
    style_notes = models.TextField()
    measurements = models.JSONField(default=dict)
    deadline = models.DateField()
    budget = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.OPEN,
    )
    created_at = models.DateTimeField(auto_now_add=True)