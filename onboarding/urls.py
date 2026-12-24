from django.urls import path
from .views import (
    KycSubmissionView,
    LanguageView,
    LoginView,
    LogoutView,
    OnboardingStatusView,
    ProfileView,
    RegisterView,
    SelfieUploadView,
    StitchingRequestView,
    TailorListView,
    TailorPortfolioView,
    TailorProfileView,
    VerificationDecisionView,
    VerificationQueueView,
)

urlpatterns = [
    path("auth/register/", RegisterView.as_view(), name="register"),
    path("auth/login/", LoginView.as_view(), name="login"),
    path("onboarding/selfie/", SelfieUploadView.as_view(), name="upload-selfie"),
    path(
        "onboarding/status/",
        OnboardingStatusView.as_view(),
        name="onboarding-status",
    ),
    path("auth/logout/", LogoutView.as_view(), name="logout"),
    path("profile/", ProfileView.as_view(), name="profile"),
    path("language/", LanguageView.as_view(), name="language"),
    path("kyc/", KycSubmissionView.as_view(), name="kyc-submission"),
    path("admin/kyc/queue/", VerificationQueueView.as_view(), name="kyc-queue"),
    path(
        "admin/kyc/<uuid:submission_id>/",
        VerificationDecisionView.as_view(),
        name="kyc-decision",
    ),
    path("tailors/profile/", TailorProfileView.as_view(), name="tailor-profile"),
    path("tailors/portfolio/", TailorPortfolioView.as_view(), name="tailor-portfolio"),
    path("tailors/", TailorListView.as_view(), name="tailor-list"),
    path("requests/", StitchingRequestView.as_view(), name="stitching-request"),
]