"""Variables disponibles dans tous les templates."""

from django.conf import settings

from .periods import current_period, month_label, period_choices


def navigation(request):
    cabinet = getattr(request, "cabinet", None)
    profile = getattr(request, "profile", None)
    period = getattr(request, "period", None) or current_period()

    client_count = 0
    if cabinet is not None:
        client_count = cabinet.clients.filter(status="actif").count()

    return {
        "app_name": "Sèbèn",
        "app_version": "0.1.0",
        "cabinet": cabinet,
        "profile": profile,
        "period": period,
        "period_label": month_label(period),
        "period_choices": period_choices(period),
        "active_nav": getattr(request, "active_nav", ""),
        "nav_client_count": client_count,
        "is_platform_admin": getattr(request, "is_platform_admin", False),
        "support_mode": getattr(request, "support_mode", False),
        "demo_mode": settings.DEBUG,
        "current_year": period[:4],
    }
