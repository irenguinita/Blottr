from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q, Subquery
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.http import FileResponse, Http404
from django.core.exceptions import EmptyResultSet
from .spatial import boundaries_geojson, nearby_distances
from datetime import timedelta
from django.views.decorators.http import require_POST

from apps.user_profile.access import (
    STATION_ROLES,
    allowed_barangays,
    can_view_citywide_map,
    get_profile,
    role_required,
    visible_incidents,
)
from apps.user_profile.models import Profile

from .forms import EvidenceUploadForm, IncidentReportForm, ReportFilterForm
from .models import (
    EvidenceFile,
    GeneratedReport,
    IncidentCategory,
    IncidentReport,
    Barangay,
)

DEFAULT_CATEGORIES = [
    "Theft", "Robbery", "Assault", "Vandalism", "Traffic Accident",
    "Public Disturbance", "Domestic Dispute", "Missing Person", "Other",
]

RADIUS_CHOICES = [100, 250, 500, 1000, 2000]  # meters
QUICK_FILTERS = {
    "today": "Today",
    "week": "Last 7 days",
    "open": "Open cases",
    "violent": "Violent incidents",
    "missing": "Missing persons",
    "evidence": "With evidence",
}
VIOLENT_CATEGORIES = ["Assault", "Robbery", "Domestic Dispute"]

def _ensure_categories():
    # First visit: fill the category list so the dropdown isn't empty
    if not IncidentCategory.objects.exists():
        IncidentCategory.objects.bulk_create(
            [IncidentCategory(category_name=n) for n in DEFAULT_CATEGORIES]
        )


def _format_when(value):
    """Format a timestamp in local (Asia/Manila) time."""
    return timezone.localtime(value).strftime("%b %d, %Y %I:%M %p")


def _print_sql(label, queryset):
    """Print the SQL behind a query (for course demos)."""
    print(f"\n--- {label} SQL ---")
    try:
        print(queryset.query)
    except EmptyResultSet:
        print("No SQL: this account has no assigned barangays.")

@login_required(login_url="login:login")
def incident_create(request):
    if not allowed_barangays(request.user).exists():
        messages.error(request, "Your account has no assigned barangay or station coverage yet.")
        return redirect("home:home")

    _ensure_categories()
    if request.method == "POST":
        form = IncidentReportForm(request.POST, user=request.user)
        if form.is_valid():
            report = form.save(commit=False)
            report.user = request.user
            report.save()
            messages.success(request, "Incident recorded successfully.")
            return redirect("incidents:list")
    else:
        form = IncidentReportForm(user=request.user)
    own_ids = allowed_barangays(request.user).values_list("pk", flat=True)
    return render(request, "incidents/incident_form.html", {
        "form": form,
        "boundaries": boundaries_geojson(own_ids),
    })


def _apply_quick_filter(reports, key):
    today = timezone.localdate()
    if key == "today":
        return reports.filter(occurrence_timestamp__date=today)
    if key == "week":
        return reports.filter(
            occurrence_timestamp__date__gte=today - timedelta(days=6),
            occurrence_timestamp__date__lte=today,
        )
    if key == "open":
        return reports.filter(status="open")
    if key == "violent":
        return reports.filter(category__category_name__in=VIOLENT_CATEGORIES)
    if key == "missing":
        return reports.filter(category__category_name="Missing Person")
    if key == "evidence":
        return reports.filter(id__in=Subquery(EvidenceFile.objects.values("report_id")))
    return reports


@login_required(login_url="login:login")
def incident_list(request):
    quick = request.GET.get("quick", "")
    if quick not in QUICK_FILTERS:
        quick = ""

    reports = visible_incidents(request.user).select_related(
        "category", "barangay", "user"
    )
    # Filter first, then take the 50 most recent
    reports = _apply_quick_filter(reports, quick)[:50]
    _print_sql("JOIN", reports)
    profile = get_profile(request.user)
    return render(request, "incidents/incident_list.html", {
        "reports": reports,
        "quick": quick,
        "quick_filters": QUICK_FILTERS,
        "can_update_status": bool(profile and profile.role in STATION_ROLES),
        "status_choices": IncidentReport.STATUS_CHOICES,
    })

@login_required(login_url="login:login")
def incident_map(request):
    # Optional date range from the URL: ?date_from=2026-11-01&date_to=2026-11-25
    date_from = parse_date(request.GET.get("date_from", ""))
    date_to = parse_date(request.GET.get("date_to", ""))

    # If the dates are the wrong way round, swap them instead of showing nothing
    if date_from and date_to and date_from > date_to:
        date_from, date_to = date_to, date_from

    # Station roles see every pin; others see only their own area
    if can_view_citywide_map(request.user):
        reports = IncidentReport.objects.all()
    else:
        reports = visible_incidents(request.user)

    reports = reports.select_related("category")
    if date_from:
        reports = reports.filter(occurrence_timestamp__date__gte=date_from)
    if date_to:
        reports = reports.filter(occurrence_timestamp__date__lte=date_to)

    own_ids = set(allowed_barangays(request.user).values_list("pk", flat=True))
    points = []
    for r in reports.select_related("barangay"):
        point = {"lat": r.latitude, "lng": r.longitude, "cat": r.category.category_name}
        # Details and a link only for incidents in the user's area
        if r.barangay_id in own_ids:
            point.update({
                "when": _format_when(r.occurrence_timestamp),
                "barangay": r.barangay.name,
                "status": r.get_status_display(),
                "url": reverse("incidents:detail", args=[r.pk]),
            })
        points.append(point)

    categories = IncidentCategory.objects.all()
    if can_view_citywide_map(request.user):
        outline_ids = Barangay.objects.values_list("pk", flat=True)
    else:
        outline_ids = own_ids
    return render(
        request,
        "incidents/incident_map.html",
        {
            "points": points,
            "categories": categories,
            "date_from": date_from.isoformat() if date_from else "",
            "date_to": date_to.isoformat() if date_to else "",
            "boundaries": boundaries_geojson(outline_ids, own_ids),
        },
    )


@login_required(login_url="login:login")
def evidence_vault(request, pk):
    # Incidents outside the user's area return "404 Not Found"
    report = get_object_or_404(
        visible_incidents(request.user).select_related("category", "barangay"),
        pk=pk,
    )
    if request.method == "POST":
        form = EvidenceUploadForm(request.POST, request.FILES)
        if form.is_valid():
            for f in form.cleaned_data["files"]:
                EvidenceFile.objects.create(
                    report=report,
                    file=f,
                    original_name=f.name,
                    uploaded_by=request.user,
                )
            messages.success(request, "Evidence uploaded successfully.")
            return redirect("incidents:evidence", pk=report.pk)
    else:
        form = EvidenceUploadForm()

    return render(
        request,
        "incidents/evidence_vault.html",
        {"report": report, "form": form, "files": report.evidence_files.all()},
    )

@login_required(login_url="login:login")
def evidence_file(request, pk):
    # Only files attached to incidents in the user's area can be found
    evidence = get_object_or_404(
        EvidenceFile.objects.filter(report__in=visible_incidents(request.user)),
        pk=pk,
    )
    try:
        handle = evidence.file.open("rb")
    except FileNotFoundError:
        raise Http404("File not found.")

    # Images and PDFs open in the browser; Word files download
    inline = evidence.is_image or evidence.file.name.lower().endswith(".pdf")
    response = FileResponse(
        handle,
        as_attachment=not inline,
        filename=evidence.original_name or evidence.file.name.split("/")[-1],
    )
    response["Cache-Control"] = "private, no-store"
    return response

@role_required(Profile.ROLE_STATION_ADMIN)
def report_generator(request):
    if not allowed_barangays(request.user).exists():
        messages.error(request, "Your station has no covered barangays yet.")
        return redirect("home:home")

    form = ReportFilterForm(request.GET or None, user=request.user)
    context = {"form": form, "generated": False}

    if request.GET and form.is_valid():
        start = form.cleaned_data["date_from"]
        end = form.cleaned_data["date_to"]
        barangay = form.cleaned_data["barangay"]

        incidents = visible_incidents(request.user).select_related(
            "category", "barangay"
        ).filter(
            occurrence_timestamp__date__gte=start,
            occurrence_timestamp__date__lte=end,
        )
        if barangay:
            incidents = incidents.filter(barangay=barangay)

        by_category = list(
            incidents.values("category__category_name")
            .annotate(total=Count("id"))
            .order_by("-total")
        )
        by_barangay = list(
            incidents.values("barangay__name")
            .annotate(total=Count("id"))
            .order_by("-total")
        )

        ordered = incidents.order_by("-occurrence_timestamp")
        total = ordered.count()

        # Data for the Leaflet map (one marker per incident in this report)
        points = [
            {
                "lat": r.latitude,
                "lng": r.longitude,
                "cat": r.category.category_name,
                "barangay": r.barangay.name if r.barangay else "Unassigned",
                "when": _format_when(r.occurrence_timestamp),
            }
            for r in ordered
        ]

        # Save a history row (matches the GENERATED_REPORTS table in the ERD)
        GeneratedReport.objects.create(
            generated_by=request.user,
            barangay=barangay,
            date_range_start=start,
            date_range_end=end,
        )

        context.update(
            {
                "generated": True,
                "start": start,
                "end": end,
                "barangay": barangay,
                "incidents": ordered,
                "total": total,
                "by_category": by_category,
                "by_barangay": by_barangay,
                "top_category": by_category[0] if by_category else None,
                "top_barangay": by_barangay[0] if by_barangay else None,
                "generated_at": timezone.now(),
                "points": points,
            }
        )

    return render(request, "incidents/report.html", context)


@login_required(login_url="login:login")
def incident_detail(request, pk):
    # Incidents outside the user's area return 404
    report = get_object_or_404(
        visible_incidents(request.user).select_related("category", "barangay", "user"),
        pk=pk,
    )
    return render(request, "incidents/incident_detail.html", {
        "report": report,
        "evidence_count": report.evidence_files.count(),
    })


@role_required(Profile.ROLE_STATION_ADMIN)
def report_history(request):
    profile = get_profile(request.user)
    reports = GeneratedReport.objects.none()
    if profile.station_id:
        # Single-barangay reports in this area, plus this station's "all" reports
        reports = GeneratedReport.objects.filter(
            Q(barangay__in=allowed_barangays(request.user))
            | Q(
                barangay__isnull=True,
                generated_by__profile__station_id=profile.station_id,
            )
        ).select_related("generated_by", "barangay")[:50]
    return render(request, "incidents/report_history.html", {"reports": reports})

@login_required(login_url="login:login")
def nearby_incidents(request, pk):
    allowed = visible_incidents(request.user).select_related("category", "barangay")
    report = get_object_or_404(allowed, pk=pk)

    # Accept only the listed distances; anything else falls back to 500 m
    try:
        radius = int(request.GET.get("radius", 500))
    except ValueError:
        radius = 500
    if radius not in RADIUS_CHOICES:
        radius = 500

    barangay_ids = list(allowed_barangays(request.user).values_list("pk", flat=True))
    rows = nearby_distances(report.pk, barangay_ids, radius)

    # Load the matching objects, keeping the closest-first order
    found = allowed.in_bulk([incident_id for incident_id, _ in rows])
    results = [
        {"incident": found[incident_id], "distance": distance}
        for incident_id, distance in rows
        if incident_id in found
    ]

    return render(request, "incidents/nearby.html", {
        "report": report,
        "radius": radius,
        "radius_choices": RADIUS_CHOICES,
        "results": results,
    })

@role_required(*STATION_ROLES)
@require_POST
def update_status(request, pk):
    # Incidents outside the user's station area return 404
    report = get_object_or_404(visible_incidents(request.user), pk=pk)

    status = request.POST.get("status", "")
    if status in dict(IncidentReport.STATUS_CHOICES):
        report.status = status
        report.save(update_fields=["status"])
        messages.success(
            request,
            f"Incident #{report.pk} marked as {report.get_status_display()}.",
        )
    else:
        messages.error(request, "Invalid status.")

    # Return to the same quick filter the user was viewing
    url = reverse("incidents:list")
    quick = request.POST.get("quick", "")
    if quick in QUICK_FILTERS:
        url += f"?quick={quick}"
    return redirect(url)