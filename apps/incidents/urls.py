from django.urls import path
from . import views

app_name = "incidents"

urlpatterns = [
    path("", views.incident_list, name="list"),
    path("new/", views.incident_create, name="create"),
    path("map/", views.incident_map, name="map"),
    path("<int:pk>/evidence/", views.evidence_vault, name="evidence"),
    path("report/", views.report_generator, name="report"),
    path("report/history/", views.report_history, name="report_history"),
    path("with-evidence/", views.incidents_with_evidence, name="with_evidence"),
    path("evidence-file/<int:pk>/", views.evidence_file, name="evidence_file"),
    path("<int:pk>/nearby/", views.nearby_incidents, name="nearby"),
    path("<int:pk>/status/", views.update_status, name="update_status"),
]