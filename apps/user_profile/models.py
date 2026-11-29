from django.contrib.auth.models import User
from django.db import models


class Profile(models.Model):
    ROLE_OFFICER = "officer"
    ROLE_BARANGAY_DESK = "barangay_desk"
    ROLE_STATION_ADMIN = "station_admin"
    ROLE_CHOICES = [
        (ROLE_OFFICER, "Officer"),
        (ROLE_BARANGAY_DESK, "Barangay Desk"),
        (ROLE_STATION_ADMIN, "Station Admin"),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE)
    full_name = models.CharField(max_length=150, blank=True)
    bio = models.TextField(blank=True)
    role = models.CharField(
        max_length=20, choices=ROLE_CHOICES, default=ROLE_OFFICER
    )
    station = models.ForeignKey(
        "incidents.Station",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="profiles",
    )

    # Only used by Barangay Desk accounts
    barangay = models.ForeignKey(
        "incidents.Barangay",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="desk_profiles",
    )

    def __str__(self):
        return self.user.username