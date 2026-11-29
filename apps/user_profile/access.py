"""
Central role rules. Views ask this file what a user may see or do.
Anything not explicitly allowed is denied.
"""
from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect

from apps.incidents.models import Barangay, IncidentReport

from .models import Profile

from django.contrib.auth.models import User
from django.db.models import Q

# Roles that work at station level
STATION_ROLES = (Profile.ROLE_OFFICER, Profile.ROLE_STATION_ADMIN)


def get_profile(user):
    """Return the user's profile, or None if they don't have one."""
    return (
        Profile.objects.select_related("station", "barangay")
        .filter(user=user)
        .first()
    )


def allowed_barangays(user):
    """Barangays where this user may log incidents and see full details."""
    profile = get_profile(user)
    if profile is None:
        return Barangay.objects.none()

    if profile.role == Profile.ROLE_BARANGAY_DESK and profile.barangay_id:
        return Barangay.objects.filter(pk=profile.barangay_id)

    if profile.role in STATION_ROLES and profile.station_id:
        return Barangay.objects.filter(station_id=profile.station_id)

    return Barangay.objects.none()


def visible_incidents(user):
    """Incidents whose full details and evidence this user may access."""
    return IncidentReport.objects.filter(barangay__in=allowed_barangays(user))


def can_view_citywide_map(user):
    """Officers and Station Admins with a station may see all map pins."""
    profile = get_profile(user)
    return bool(
        profile and profile.role in STATION_ROLES and profile.station_id
    )


def role_required(*roles):
    """Allow a view only for the listed roles."""

    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            profile = get_profile(request.user)
            if profile is None or profile.role not in roles:
                messages.error(request, "Your role cannot open that page.")
                return redirect("home:home")
            return view_func(request, *args, **kwargs)

        return login_required(wrapper, login_url="login:login")

    return decorator

def landing_page(user):
    """The page each role sees right after logging in."""
    profile = get_profile(user)
    role = profile.role if profile else None
    if role == Profile.ROLE_BARANGAY_DESK:
        return "incidents:list"
    if role == Profile.ROLE_OFFICER:
        return "incidents:map"
    return "home:home"

def manageable_users(admin_user):
    """Accounts this Station Admin may approve or edit."""
    profile = get_profile(admin_user)
    if (
        profile is None
        or profile.role != Profile.ROLE_STATION_ADMIN
        or not profile.station_id
    ):
        return User.objects.none()

    station_staff = Q(
        profile__role__in=STATION_ROLES,
        profile__station_id=profile.station_id,
    )
    desk_staff = Q(
        profile__role=Profile.ROLE_BARANGAY_DESK,
        profile__barangay__station_id=profile.station_id,
    )
    return (
        User.objects.filter(station_staff | desk_staff, is_superuser=False)
        .exclude(pk=admin_user.pk)
        .select_related("profile", "profile__station", "profile__barangay")
        .order_by("username")
    )


def pending_users(admin_user):
    """New accounts still waiting for approval."""
    return manageable_users(admin_user).filter(
        is_active=False, last_login__isnull=True
    )