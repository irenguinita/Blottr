from django import forms
from django.utils import timezone
from .models import IncidentReport, Barangay
from .spatial import pin_inside_barangay
from apps.user_profile.access import allowed_barangays

class IncidentReportForm(forms.ModelForm):
    occurrence_timestamp = forms.DateTimeField(
        label="Date and time of incident",
        widget=forms.DateTimeInput(
            attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"
        ),
        input_formats=["%Y-%m-%dT%H:%M"],
    )

    class Meta:
        model = IncidentReport
        fields = [
            "category",
            "occurrence_timestamp",
            "narrative_description",
            "involved_parties",
            "latitude",
            "longitude",
            "barangay",
        ]
        labels = {
            "narrative_description": "Narrative description",
            "involved_parties": "Involved parties",
        }
        widgets = {
            "narrative_description": forms.Textarea(attrs={"rows": 5}),
            "involved_parties": forms.Textarea(attrs={"rows": 3}),
            "latitude": forms.HiddenInput(),
            "longitude": forms.HiddenInput(),
        }
        error_messages = {
            "latitude": {"required": "Click the map to drop a pin on the incident location."},
            "longitude": {"required": "Click the map to drop a pin on the incident location."},
        }

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        # Only this user's barangays are listed AND accepted on submit
        self.fields["barangay"].queryset = allowed_barangays(user)
        self.fields["barangay"].required = True
        self.fields["barangay"].empty_label = "Select barangay"
        # Stops future dates in the browser's date picker
        self.fields["occurrence_timestamp"].widget.attrs["max"] = (
            timezone.localtime().strftime("%Y-%m-%dT%H:%M")
        )

    def clean(self):
        cleaned = super().clean()
        barangay = cleaned.get("barangay")
        latitude = cleaned.get("latitude")
        longitude = cleaned.get("longitude")

        if barangay and latitude is not None and longitude is not None:
            if not pin_inside_barangay(barangay.pk, latitude, longitude):
                self.add_error(
                    "barangay",
                    f"The pin is outside {barangay.name}. "
                    "Move the pin or choose the correct barangay.",
                )
        return cleaned

    def clean_occurrence_timestamp(self):
        value = self.cleaned_data["occurrence_timestamp"]
        if value > timezone.now():
            raise forms.ValidationError("The incident date and time cannot be in the future.")
        return value

class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultipleFileField(forms.FileField):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("widget", MultipleFileInput())
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        single_clean = super().clean
        if isinstance(data, (list, tuple)):
            return [single_clean(d, initial) for d in data]
        return [single_clean(data, initial)]


class EvidenceUploadForm(forms.Form):
    ALLOWED_EXTENSIONS = (".jpg", ".jpeg", ".png", ".gif", ".webp", ".pdf", ".doc", ".docx")
    MAX_SIZE_MB = 10

    files = MultipleFileField(label="Evidence files")

    def clean_files(self):
        files = self.cleaned_data["files"]
        for f in files:
            if not f.name.lower().endswith(self.ALLOWED_EXTENSIONS):
                raise forms.ValidationError(
                    f"'{f.name}' is not an allowed file type "
                    "(images, PDF, or Word documents only)."
                )
            if f.size > self.MAX_SIZE_MB * 1024 * 1024:
                raise forms.ValidationError(
                    f"'{f.name}' is larger than {self.MAX_SIZE_MB} MB."
                )
        return files

class ReportFilterForm(forms.Form):
    date_from = forms.DateField(
        label="From", widget=forms.DateInput(attrs={"type": "date"})
    )
    date_to = forms.DateField(
        label="To", widget=forms.DateInput(attrs={"type": "date"})
    )
    barangay = forms.ModelChoiceField(
        queryset=Barangay.objects.none(),
        required=False,
        empty_label="All my station's barangays",
        label="Barangay",
    )

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["barangay"].queryset = allowed_barangays(user)

    def clean(self):
        cleaned = super().clean()
        start, end = cleaned.get("date_from"), cleaned.get("date_to")
        if start and end and start > end:
            raise forms.ValidationError("'From' date must be on or before 'To' date.")
        return cleaned