from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Subquery
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.dateparse import parse_date

from apps.user_profile.models import Profile

from .forms import EvidenceUploadForm, IncidentReportForm, ReportFilterForm
from .models import (
    EvidenceFile,
    GeneratedReport,
    IncidentCategory,
    IncidentReport,
)

DEFAULT_CATEGORIES = [
    "Theft", "Robbery", "Assault", "Vandalism", "Traffic Accident",
    "Public Disturbance", "Domestic Dispute", "Missing Person", "Other",
]


def station_admin_required(view_func):
    """Only let Station Admins into the view; everyone else goes to the dashboard."""

    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        is_admin = Profile.objects.filter(
            user=request.user, role=Profile.ROLE_STATION_ADMIN
        ).exists()
        if not is_admin:
            messages.error(request, "Only Station Admins can open that page.")
            return redirect("home:home")
        return view_func(request, *args, **kwargs)

    return wrapper


def _ensure_categories():
    # First visit: fill the category list so the dropdown isn't empty
    if not IncidentCategory.objects.exists():
        IncidentCategory.objects.bulk_create(
            [IncidentCategory(category_name=n) for n in DEFAULT_CATEGORIES]
        )


@login_required(login_url="login:login")
def incident_create(request):
    _ensure_categories()
    if request.method == "POST":
        form = IncidentReportForm(request.POST)
        if form.is_valid():
            report = form.save(commit=False)
            report.user = request.user
            report.save()
            messages.success(request, "Incident recorded successfully.")
            return redirect("incidents:list")
    else:
        form = IncidentReportForm()
    return render(request, "incidents/incident_form.html", {"form": form})


@login_required(login_url="login:login")
def incident_list(request):
    reports = IncidentReport.objects.select_related("category", "barangay", "user")[:50]
    print("\n--- JOIN SQL ---")
    print(reports.query)
    return render(request, "incidents/incident_list.html", {"reports": reports})


@login_required(login_url="login:login")
def incident_map(request):
    # Optional date range from the URL: ?date_from=2026-11-01&date_to=2026-11-25
    date_from = parse_date(request.GET.get("date_from", ""))
    date_to = parse_date(request.GET.get("date_to", ""))

    # If the dates are the wrong way round, swap them instead of showing nothing
    if date_from and date_to and date_from > date_to:
        date_from, date_to = date_to, date_from

    reports = IncidentReport.objects.select_related("category")
    if date_from:
        reports = reports.filter(occurrence_timestamp__date__gte=date_from)
    if date_to:
        reports = reports.filter(occurrence_timestamp__date__lte=date_to)

    points = [
        {
            "lat": r.latitude,
            "lng": r.longitude,
            "cat": r.category.category_name,
            "when": r.occurrence_timestamp.strftime("%b %d, %Y %I:%M %p"),
        }
        for r in reports
    ]
    categories = IncidentCategory.objects.all()
    return render(
        request,
        "incidents/incident_map.html",
        {
            "points": points,
            "categories": categories,
            "date_from": date_from.isoformat() if date_from else "",
            "date_to": date_to.isoformat() if date_to else "",
        },
    )


@login_required(login_url="login:login")
def evidence_vault(request, pk):
    report = get_object_or_404(
        IncidentReport.objects.select_related("category", "barangay"), pk=pk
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
def report_generator(request):
    form = ReportFilterForm(request.GET or None)
    context = {"form": form, "generated": False}

    if request.GET and form.is_valid():
        start = form.cleaned_data["date_from"]
        end = form.cleaned_data["date_to"]
        barangay = form.cleaned_data["barangay"]

        incidents = IncidentReport.objects.select_related(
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
                "when": r.occurrence_timestamp.strftime("%b %d, %Y %I:%M %p"),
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
def incidents_with_evidence(request):
    report_ids_with_files = EvidenceFile.objects.values("report_id")

    reports = IncidentReport.objects.select_related("category", "barangay").filter(
        id__in=Subquery(report_ids_with_files)
    ).order_by("-occurrence_timestamp")

    print("\n--- SUBQUERY SQL ---")
    print(reports.query)
    return render(request, "incidents/incidents_with_evidence.html", {"reports": reports})


@login_required(login_url="login:login")
@station_admin_required
def report_history(request):
    reports = GeneratedReport.objects.select_related(
        "generated_by", "barangay"
    )[:50]
    return render(request, "incidents/report_history.html", {"reports": reports})