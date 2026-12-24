import django.db.models.deletion
import uuid
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("onboarding", "0002_hash_passwords"),
    ]

    operations = [
        migrations.AddField(
            model_name="useraccount",
            name="name",
            field=models.CharField(blank=True, max_length=120),
        ),
        migrations.AddField(
            model_name="useraccount",
            name="preferred_language",
            field=models.CharField(
                choices=[("en", "English"), ("ur", "Urdu")],
                default="en",
                max_length=5,
            ),
        ),
        migrations.AlterField(
            model_name="useraccount",
            name="role",
            field=models.CharField(
                choices=[
                    ("CUSTOMER", "Customer"),
                    ("TAILOR", "Home-Based Women Tailor"),
                    ("ADMINISTRATOR", "Administrator"),
                ],
                max_length=20,
            ),
        ),
        migrations.AlterField(
            model_name="useraccount",
            name="verification_status",
            field=models.CharField(
                choices=[
                    ("PENDING", "Pending"),
                    ("SELFIE_CAPTURED", "Selfie Captured"),
                    ("IN_REVIEW", "In Review"),
                    ("REJECTED", "Rejected"),
                    ("VERIFIED", "Verified"),
                ],
                default="PENDING",
                max_length=20,
            ),
        ),
        migrations.CreateModel(
            name="Profile",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("name", models.CharField(max_length=120)),
                ("area_name", models.CharField(choices=[("JOHAR_TOWN", "Johar Town"), ("WAPDA_TOWN", "Wapda Town"), ("OUT_OF_PILOT", "Outside Pilot Area")], max_length=20)),
                ("profile_photo_key", models.CharField(blank=True, max_length=512)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("user", models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name="profile", to="onboarding.useraccount")),
            ],
        ),
        migrations.CreateModel(
            name="KycSubmission",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("cnic_front_key", models.CharField(max_length=512)),
                ("cnic_back_key", models.CharField(max_length=512)),
                ("selfie_key", models.CharField(max_length=512)),
                ("extracted_name", models.CharField(blank=True, max_length=120)),
                ("extracted_cnic_number", models.CharField(blank=True, max_length=20)),
                ("face_match_score", models.DecimalField(blank=True, decimal_places=4, max_digits=5, null=True)),
                ("submitted_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("user", models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name="kyc_submission", to="onboarding.useraccount")),
            ],
        ),
        migrations.CreateModel(
            name="VerificationDecision",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("approved", models.BooleanField()),
                ("reason", models.TextField(blank=True)),
                ("decided_at", models.DateTimeField(auto_now=True)),
                ("administrator", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="verification_decisions", to="onboarding.useraccount")),
                ("submission", models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name="decision", to="onboarding.kycsubmission")),
            ],
        ),
        migrations.CreateModel(
            name="DocumentAccessAudit",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("accessed_at", models.DateTimeField(auto_now_add=True)),
                ("administrator", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="document_accesses", to="onboarding.useraccount")),
                ("submission", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="access_audits", to="onboarding.kycsubmission")),
            ],
        ),
        migrations.CreateModel(
            name="TailorProfile",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("experience_years", models.PositiveIntegerField(default=0)),
                ("specialties", models.JSONField(default=list)),
                ("area_name", models.CharField(choices=[("JOHAR_TOWN", "Johar Town"), ("WAPDA_TOWN", "Wapda Town"), ("OUT_OF_PILOT", "Outside Pilot Area")], max_length=20)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("user", models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name="tailor_profile", to="onboarding.useraccount")),
            ],
        ),
        migrations.CreateModel(
            name="PortfolioImage",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("image_key", models.CharField(max_length=512)),
                ("uploaded_at", models.DateTimeField(auto_now_add=True)),
                ("tailor_profile", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="portfolio", to="onboarding.tailorprofile")),
            ],
        ),
        migrations.CreateModel(
            name="StitchingRequest",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("garment_type", models.CharField(max_length=100)),
                ("fabric_details", models.CharField(max_length=500)),
                ("style_notes", models.TextField()),
                ("measurements", models.JSONField(default=dict)),
                ("deadline", models.DateField()),
                ("budget", models.DecimalField(decimal_places=2, max_digits=10)),
                ("status", models.CharField(choices=[("OPEN", "Open"), ("CANCELLED", "Cancelled")], default="OPEN", max_length=20)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("customer", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="stitching_requests", to="onboarding.useraccount")),
                ("tailor", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="received_requests", to="onboarding.useraccount")),
            ],
        ),
    ]
