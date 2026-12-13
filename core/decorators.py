"""Décorateurs de l'espace cabinet."""

from functools import wraps

from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect


def workspace_required(view_func):
    """Exige une connexion et un cabinet rattaché, sauf en mode support."""

    @login_required
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if request.user.is_superuser and not getattr(request, "support_mode", False):
            return redirect("platform_dashboard")
        if request.cabinet is None:
            return redirect("billing")
        return view_func(request, *args, **kwargs)

    return _wrapped
