"""Contexte commun aux pages SaaS."""

from .models import PlatformSettings


def platform(request):
    """Le nom du produit et le support sont utiles même avant connexion."""
    context = {"platform_settings": PlatformSettings.load()}
    user = getattr(request, "user", None)
    if user is None or not user.is_authenticated:
        return context
    context.update(
        {
            "is_platform_admin": user.is_superuser,
            "subscription": getattr(request, "subscription", None),
            "subscription_state": getattr(request, "subscription_state", None),
        }
    )
    return context
