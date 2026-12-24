from django.contrib import admin
from .models import (
    DocumentAccessAudit,
    KycSubmission,
    PortfolioImage,
    Profile,
    StitchingRequest,
    TailorProfile,
    UserAccount,
    VerificationDecision,
)

admin.site.register(UserAccount)
admin.site.register(Profile)
admin.site.register(KycSubmission)
admin.site.register(VerificationDecision)
admin.site.register(DocumentAccessAudit)
admin.site.register(TailorProfile)
admin.site.register(PortfolioImage)
admin.site.register(StitchingRequest)
