from django import forms

from apps.incidents.models import Barangay

from .access import allowed_barangays
from .models import Profile


class RoleAssignmentForm(forms.Form):
    role = forms.ChoiceField(choices=Profile.ROLE_CHOICES)
    barangay = forms.ModelChoiceField(
        queryset=Barangay.objects.none(),
        required=False,
        empty_label="— None —",
        label="Barangay (Barangay Desk only)",
    )

    def __init__(self, *args, admin_user, **kwargs):
        super().__init__(*args, **kwargs)
        # Only barangays covered by the admin's station are accepted
        self.fields["barangay"].queryset = allowed_barangays(admin_user)

    def clean(self):
        cleaned = super().clean()
        if (
            cleaned.get("role") == Profile.ROLE_BARANGAY_DESK
            and not cleaned.get("barangay")
        ):
            self.add_error("barangay", "Choose a barangay for a Barangay Desk account.")
        return cleaned

    

class ProfileEditForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ["full_name", "bio"]
        labels = {"full_name": "Full name", "bio": "Bio"}
        widgets = {
            "full_name": forms.TextInput(),
            "bio": forms.Textarea(attrs={"rows": 5}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.required = False