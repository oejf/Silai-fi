from django.urls import path
from .views import (
    LoginView,
    OnboardingStatusView,
    RegisterView,
    SelfieUploadView,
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
]