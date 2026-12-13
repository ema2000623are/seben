"""Middleware de contexte : période active, cabinet et profil."""

from .models import Cabinet, UserProfile
from .periods import current_period, valid_period


class WorkspaceMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        requested_period = request.GET.get("periode")
        period = request.session.get("seben.period")

        if valid_period(requested_period):
            period = requested_period
            request.session["seben.period"] = requested_period
        if not valid_period(period):
            period = current_period()

        request.period = period
        request.profile = None
        request.cabinet = None
        request.is_platform_admin = False
        request.support_mode = False

        user = getattr(request, "user", None)
        if user is not None and user.is_authenticated:
            request.is_platform_admin = user.is_superuser
            if user.is_superuser:
                support_id = request.session.get("support_cabinet_id")
                if support_id:
                    cabinet = Cabinet.objects.filter(pk=support_id).first()
                    if cabinet is not None:
                        request.cabinet = cabinet
                        request.support_mode = True
                    else:
                        request.session.pop("support_cabinet_id", None)
            else:
                profile = (
                    UserProfile.objects.select_related("cabinet", "user")
                    .filter(user=user)
                    .first()
                )
                request.profile = profile
                if profile is not None and profile.cabinet_id:
                    request.cabinet = profile.cabinet

        return self.get_response(request)
