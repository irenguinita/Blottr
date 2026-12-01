from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.shortcuts import render, redirect
from .access import visible_incidents
from .models import Profile
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm

from apps.incidents.models import IncidentReport

from .models import Profile




@login_required(login_url="login:login")
def profile_view(request):
    # get_or_create: makes a blank profile the first time a user visits
    profile, _ = Profile.objects.get_or_create(user=request.user)

    if request.method == "POST":
        profile.full_name = request.POST.get("full_name", "")
        profile.bio = request.POST.get("bio", "")
        profile.save()
        messages.success(request, "Profile updated.")
        return redirect("user_profile:profile")

    # The user's own 10 most recent entries that are still in their area
    history = (
        visible_incidents(request.user)
        .filter(user=request.user)
        .select_related("category", "barangay")
        .order_by("-occurrence_timestamp")[:10]
    )

    return render(
        request,
        "user_profile/profile.html",
        {"profile": profile, "history": history},
    )

@login_required(login_url="login:login")
def change_password(request):
    # Django's form checks the old password and applies the password rules
    form = PasswordChangeForm(request.user, request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        update_session_auth_hash(request, user)  # keeps the user logged in
        messages.success(request, "Password changed.")
        return redirect("user_profile:profile")
    return render(request, "user_profile/change_password.html", {"form": form})