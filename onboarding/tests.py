import io
import shutil
import tempfile
from django.contrib.auth.hashers import check_password
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image
from rest_framework import status
from rest_framework.test import APIClient

from .models import Locality, Role, UserAccount, VerificationStatus

TEMP_MEDIA_ROOT = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=TEMP_MEDIA_ROOT)
class Sprint1OnboardingTDDTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(TEMP_MEDIA_ROOT, ignore_errors=True)
        super().tearDownClass()

    def test_registration_requires_privacy_consent(self):
        response = self.client.post(
            reverse("register"),
            {
                "phone_or_email": "tailor1@example.com",
                "password": "testpassword123",
                "role": Role.TAILOR,
                "consent_accepted": False,
                "latitude": 31.4697,
                "longitude": 74.2728,
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(UserAccount.objects.count(), 0)

    def test_registration_detects_johar_town_and_masks_exact_address(self):
        response = self.client.post(
            reverse("register"),
            {
                "phone_or_email": "tailor2@example.com",
                "password": "testpassword123",
                "role": Role.TAILOR,
                "consent_accepted": True,
                "street_address": "House 123, Block G, Johar Town, Lahore",
                "latitude": 31.4697,
                "longitude": 74.2728,
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        user = UserAccount.objects.get(phone_or_email="tailor2@example.com")
        self.assertNotEqual(user.password_hash, "testpassword123")
        self.assertTrue(check_password("testpassword123", user.password_hash))
        self.assertEqual(user.verification_status, VerificationStatus.PENDING)
        self.assertEqual(user.location_record.area_name, Locality.JOHAR_TOWN)
        self.assertTrue(user.location_record.is_within_pilot_area)
        self.assertNotIn("House 123", user.location_record.masked_address_label)
        self.assertNotIn("House 123", str(response.data))

    def test_registration_flags_outside_pilot_area(self):
        response = self.client.post(
            reverse("register"),
            {
                "phone_or_email": "customer_far@example.com",
                "password": "testpassword123",
                "role": Role.CUSTOMER,
                "consent_accepted": True,
                "latitude": 31.5204,
                "longitude": 74.3587,
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user = UserAccount.objects.get(phone_or_email="customer_far@example.com")
        self.assertEqual(user.location_record.area_name, Locality.OUT_OF_PILOT)
        self.assertFalse(user.location_record.is_within_pilot_area)

    def test_login_with_registered_credentials(self):
        self.client.post(
            reverse("register"),
            {
                "phone_or_email": "customer1@example.com",
                "password": "secret123",
                "role": Role.CUSTOMER,
                "consent_accepted": True,
                "latitude": 31.4469,
                "longitude": 74.2655,
            },
            format="json",
        )

        response = self.client.post(
            reverse("login"),
            {
                "phone_or_email": "customer1@example.com",
                "password": "secret123",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("user_id", response.data)
        self.assertIn("token", response.data)

        status_response = self.client.get(
            reverse("onboarding-status"),
            HTTP_AUTHORIZATION=f"Bearer {response.data['token']}",
        )
        self.assertEqual(status_response.status_code, status.HTTP_200_OK)

    def test_login_rejects_an_incorrect_password(self):
        self.client.post(
            reverse("register"),
            {
                "phone_or_email": "incorrect-password@example.com",
                "password": "correct-password",
                "role": Role.CUSTOMER,
                "consent_accepted": True,
                "latitude": 31.4697,
                "longitude": 74.2728,
            },
            format="json",
        )

        response = self.client.post(
            reverse("login"),
            {
                "phone_or_email": "incorrect-password@example.com",
                "password": "wrong-password",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_selfie_upload_updates_onboarding_status(self):
        reg = self.client.post(
            reverse("register"),
            {
                "phone_or_email": "tailor3@example.com",
                "password": "secret123",
                "role": Role.TAILOR,
                "consent_accepted": True,
                "latitude": 31.4697,
                "longitude": 74.2728,
            },
            format="json",
        )
        user_id = reg.data["user_id"]
        img_buffer = io.BytesIO()
        Image.new("RGB", (10, 10), color="red").save(img_buffer, format="JPEG")
        dummy_selfie = SimpleUploadedFile(
            "selfie.jpg", img_buffer.getvalue(), content_type="image/jpeg"
        )

        response = self.client.post(
            reverse("upload-selfie"),
            {"selfie": dummy_selfie},
            format="multipart",
            HTTP_AUTHORIZATION=f"Bearer {reg.data['token']}",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        user = UserAccount.objects.get(id=user_id)
        self.assertEqual(user.verification_status, VerificationStatus.SELFIE_CAPTURED)
        self.assertTrue(bool(user.selfie_onboarding.selfie_key))

    def test_selfie_upload_requires_a_valid_bearer_token(self):
        response = self.client.post(
            reverse("upload-selfie"),
            {},
            format="multipart",
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

        response = self.client.get(
            reverse("onboarding-status"),
            HTTP_AUTHORIZATION="Bearer invalid",
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_onboarding_status_returns_masked_location(self):
        registration = self.client.post(
            reverse("register"),
            {
                "phone_or_email": "status@example.com",
                "password": "secret123",
                "role": Role.CUSTOMER,
                "consent_accepted": True,
                "latitude": 31.4697,
                "longitude": 74.2728,
            },
            format="json",
        )

        response = self.client.get(
            reverse("onboarding-status"),
            HTTP_AUTHORIZATION=f"Bearer {registration.data['token']}",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.data["verification_status"],
            VerificationStatus.PENDING,
        )
        self.assertEqual(response.data["masked_address_label"], "Johar Town, Lahore")