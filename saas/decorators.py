"""Décorateurs de la console SaaS."""

from functools import wraps

from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect


def platform_admin_required(view_func):
    @login_required
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_superuser:
            return redirect("dashboard")
        return view_func(request, *args, **kwargs)

    return _wrapped
