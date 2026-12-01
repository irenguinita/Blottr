"""Dashboard calculations: alert levels and weekly trends per barangay."""
from datetime import timedelta

from django.db.models import Count, Q
from django.utils import timezone

# Unresolved incidents in the last 7 days needed for each level
HIGH_THRESHOLD = 5
ELEVATED_THRESHOLD = 2


def _alert_level(active_count):
    if active_count >= HIGH_THRESHOLD:
        return "High"
    if active_count >= ELEVATED_THRESHOLD:
        return "Elevated"
    return "Normal"


def barangay_overview(barangays):
    """Add counts, trend and alert level to each barangay, busiest first."""
    today = timezone.localdate()
    week_start = today - timedelta(days=6)
    previous_start = week_start - timedelta(days=7)

    this_week = Q(
        incident_reports__occurrence_timestamp__date__gte=week_start,
        incident_reports__occurrence_timestamp__date__lte=today,
    )
    last_week = Q(
        incident_reports__occurrence_timestamp__date__gte=previous_start,
        incident_reports__occurrence_timestamp__date__lt=week_start,
    )
    unresolved = Q(incident_reports__status__in=["open", "under_investigation"])

    # One GROUP BY query with a conditional COUNT for each column
    rows = list(
        barangays.annotate(
            current=Count("incident_reports", filter=this_week),
            previous=Count("incident_reports", filter=last_week),
            active=Count("incident_reports", filter=this_week & unresolved),
        ).order_by("-active", "-current", "name")
    )

    for b in rows:
        b.alert = _alert_level(b.active)
        b.change = b.current - b.previous
        b.change_size = abs(b.change)
    return rows