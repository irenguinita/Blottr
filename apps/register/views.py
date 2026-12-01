"""
REGISTER feature — owns account creation. Kept separate from Login,
even though both touch the User model, because they're different
business capabilities (create vs. authenticate).
"""
from django.contrib import messages
from django.contrib.auth.models import User
from django.db import transaction
from django.shortcuts import redirect, render

from apps.incidents.models import Barangay, Station
from apps.user_profile.models import Profile
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

# Station Admin is deliberately left out: only an existing admin can assign it.
SELF_REGISTER_ROLES = [
    (Profile.ROLE_OFFICER, "Police Officer"),
    (Profile.ROLE_BARANGAY_DESK, "Barangay Desk"),
]


def _find(model, pk):
    """Return the row with this id, or None if the id is empty or invalid."""
    if pk and pk.isdecimal():
        return model.objects.filter(pk=pk).first()
    return None


def _form_context(**extra):
    """Data the register template needs every time it is rendered."""
    context = {
        "roles": SELF_REGISTER_ROLES,
        "stations": Station.objects.order_by("name"),
        "barangays": Barangay.objects.order_by("name"),
    }
    context.update(extra)
    return context


def register_view(request):
    if request.method != "POST":
        return render(request, "register/register.html", _form_context())

    username = request.POST.get("username", "").strip()
    password = request.POST.get("password", "")
    confirm_password = request.POST.get("confirm_password", "")
    role = request.POST.get("role", "")
    station = None
    barangay = None
    error = None

    if not username or not password:
        error = "Username and password are required."
    elif password != confirm_password:
        error = "Passwords do not match."
    elif User.objects.filter(username=username).exists():
        error = "Username already exists."
    elif role == Profile.ROLE_OFFICER:
        station = _find(Station, request.POST.get("station"))
        if station is None:
            error = "Police Officers must choose a station."
    elif role == Profile.ROLE_BARANGAY_DESK:
        barangay = _find(Barangay, request.POST.get("barangay"))
        if barangay is None:
            error = "Barangay Desk accounts must choose a barangay."
    else:
        error = "Please choose a valid role."

    # Run the password rules from settings.py
    if error is None:
        try:
            validate_password(password, user=User(username=username))
        except ValidationError as exc:
            error = " ".join(exc.messages)

    if error:
        return render(request, "register/register.html", _form_context(
            error=error, values=request.POST
        ))

    # Save both rows together: if one fails, neither is kept
    with transaction.atomic():
        user = User.objects.create_user(
            username=username, password=password, is_active=False
        )
        Profile.objects.update_or_create(
            user=user,
            defaults={"role": role, "station": station, "barangay": barangay},
        )
    messages.success(request, "Account created! A Station Admin must approve it before you can log in.")
    return redirect("login:login")