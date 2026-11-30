"""Station Admin pages for approving accounts and assigning roles."""
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .access import (
    STATION_ROLES,
    get_profile,
    manageable_users,
    pending_users,
    role_required,
)
from .forms import RoleAssignmentForm
from .models import Profile


@role_required(Profile.ROLE_STATION_ADMIN)
def manage_users(request):
    accounts = manageable_users(request.user).exclude(
        is_active=False, last_login__isnull=True
    )
    return render(request, "user_profile/manage_users.html", {
        "pending": pending_users(request.user),
        "accounts": accounts,
    })


@role_required(Profile.ROLE_STATION_ADMIN)
@require_POST
def approve_user(request, pk):
    target = get_object_or_404(pending_users(request.user), pk=pk)
    target.is_active = True
    target.save(update_fields=["is_active"])
    messages.success(request, f"{target.username} has been approved.")
    return redirect("user_profile:manage_users")


@role_required(Profile.ROLE_STATION_ADMIN)
@require_POST
def reject_user(request, pk):
    # Only never-used, pending accounts can be deleted
    target = get_object_or_404(pending_users(request.user), pk=pk)
    username = target.username
    target.delete()
    messages.success(request, f"{username} was rejected and removed.")
    return redirect("user_profile:manage_users")


@role_required(Profile.ROLE_STATION_ADMIN)
def edit_user(request, pk):
    target = get_object_or_404(manageable_users(request.user), pk=pk)
    profile = target.profile
    station = get_profile(request.user).station

    if request.method == "POST":
        form = RoleAssignmentForm(request.POST, admin_user=request.user)
        if form.is_valid():
            role = form.cleaned_data["role"]
            profile.role = role
            profile.station = station if role in STATION_ROLES else None
            profile.barangay = (
                form.cleaned_data["barangay"]
                if role == Profile.ROLE_BARANGAY_DESK
                else None
            )
            profile.save()
            messages.success(request, f"Role updated for {target.username}.")
            return redirect("user_profile:manage_users")
    else:
        form = RoleAssignmentForm(
            admin_user=request.user,
            initial={"role": profile.role, "barangay": profile.barangay_id},
        )

    return render(request, "user_profile/edit_user.html", {
        "form": form,
        "target": target,
        "station": station,
    })