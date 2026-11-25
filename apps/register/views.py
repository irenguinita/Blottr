"""
REGISTER feature — owns account creation. Kept separate from Login,
even though both touch the User model, because they're different
business capabilities (create vs. authenticate).
"""
from django.contrib.auth.models import User
from django.shortcuts import render, redirect
from django.contrib import messages

from apps.incidents.models import Station
from apps.user_profile.models import Profile


def _form_context(**extra):
    """Data the register template needs every time it is rendered."""
    context = {
        "roles": Profile.ROLE_CHOICES,
        "stations": Station.objects.order_by("name"),
    }
    context.update(extra)
    return context


def register_view(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")
        confirm_password = request.POST.get("confirm_password")
        role = request.POST.get("role")
        station_id = request.POST.get("station")

        if password != confirm_password:
            return render(request, "register/register.html", _form_context(
                error="Passwords do not match."
            ))

        if User.objects.filter(username=username).exists():
            return render(request, "register/register.html", _form_context(
                error="Username already exists."
            ))

        valid_roles = [value for value, label in Profile.ROLE_CHOICES]
        if role not in valid_roles:
            return render(request, "register/register.html", _form_context(
                error="Please choose a valid role."
            ))

        # Station is optional; an empty or unknown id just means "no station".
        station = Station.objects.filter(pk=station_id).first() if station_id else None

        user = User.objects.create_user(username=username, password=password)
        profile, _ = Profile.objects.get_or_create(user=user)
        profile.role = role
        profile.station = station
        profile.save()

        messages.success(request, "Account created! You can now log in.")
        return redirect("login:login")

    return render(request, "register/register.html", _form_context())