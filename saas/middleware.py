"""
Contrôle d'accès SaaS.

Un utilisateur d'entreprise dont l'abonnement est expiré, suspendu ou absent
est redirigé vers la page « Abonnement ». Le super administrateur passe
toujours. Les pages publiques (connexion, portail client) restent accessibles.
"""

from django.shortcuts import redirect

from .models import Subscription

EXEMPT_PREFIXES = (
    "/connexion/",
    "/deconnexion/",
    "/abonnement/",
    "/inscription/",
    "/static/",
    "/admin/",
    "/plateforme/",
    "/p/",
    "/favicon.ico",
)


class SubscriptionMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.subscription = None
        request.subscription_state = None

        user = getattr(request, "user", None)
        if user is not None and user.is_authenticated:
            if user.is_superuser:
                if getattr(request, "support_mode", False) and request.cabinet is not None:
                    subscription = (
                        Subscription.objects.select_related("plan", "cabinet")
                        .filter(cabinet=request.cabinet)
                        .first()
                    )
                    request.subscription = subscription
                    request.subscription_state = (
                        subscription.effective_status if subscription else "missing"
                    )
                else:
                    request.subscription_state = "platform"
            else:
                cabinet = getattr(request, "cabinet", None)
                subscription = None
                if cabinet is not None:
                    subscription = (
                        Subscription.objects.select_related("plan", "cabinet")
                        .filter(cabinet=cabinet)
                        .first()
                    )
                request.subscription = subscription
                request.subscription_state = (
                    subscription.effective_status if subscription else "missing"
                )

                if request.subscription_state not in ("active", "trial"):
                    if not request.path_info.startswith(EXEMPT_PREFIXES):
                        return redirect("billing")

        return self.get_response(request)
