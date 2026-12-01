from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.utils import timezone

from apps.user_profile.access import get_profile, visible_incidents
from apps.user_profile.models import Profile

from apps.user_profile.access import allowed_barangays, get_profile, visible_incidents
from apps.user_profile.models import Profile

from .analytics import barangay_overview


def _area_label(profile):
    """Short description of whose data the dashboard is showing."""
    if profile:
        if profile.role == Profile.ROLE_BARANGAY_DESK:
            if profile.barangay:
                return str(profile.barangay)
        elif profile.station:
            return f"barangays covered by {profile.station.name}"
    return "no assigned area yet"


@login_required(login_url="login:login")
def home_view(request):
    today = timezone.localdate()
    profile = get_profile(request.user)
    incidents = visible_incidents(request.user)
    context = {
        "today_count": incidents.filter(occurrence_timestamp__date=today).count(),
        "open_count": incidents.filter(status="open").count(),
        "investigating_count": incidents.filter(status="under_investigation").count(),
        "total_count": incidents.count(),
        "recent": incidents.select_related("category", "barangay")[:5],
        "area_label": _area_label(profile),
        "is_station_admin": bool(
            profile and profile.role == Profile.ROLE_STATION_ADMIN
        ),
        "overview": barangay_overview(allowed_barangays(request.user)),
    }
    return render(request, "home/home.html", context)