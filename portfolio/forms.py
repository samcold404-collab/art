from django import forms
from django.core.exceptions import ValidationError

from .models import ContactMessage


class HireForm(forms.ModelForm):
    website = forms.CharField(required=False, widget=forms.HiddenInput)
    form_started_at = forms.IntegerField(required=False, widget=forms.HiddenInput)

    class Meta:
        model = ContactMessage
        fields = ("name", "email", "organisation", "message")
        widgets = {
            "name": forms.TextInput(attrs={"autocomplete": "name"}),
            "email": forms.EmailInput(attrs={"autocomplete": "email"}),
            "organisation": forms.TextInput(attrs={"autocomplete": "organization"}),
            "message": forms.Textarea(
                attrs={"rows": 7, "placeholder": "Tell me about the opportunity"}
            ),
        }

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("website"):
            raise ValidationError("Your submission could not be accepted.")
        return cleaned


class ArtworkInterestForm(forms.ModelForm):
    website = forms.CharField(required=False, widget=forms.HiddenInput)
    form_started_at = forms.IntegerField(required=False, widget=forms.HiddenInput)

    class Meta:
        model = ContactMessage
        fields = ("name", "email", "organisation", "message")
        widgets = {
            "name": forms.TextInput(attrs={"autocomplete": "name"}),
            "email": forms.EmailInput(attrs={"autocomplete": "email"}),
            "organisation": forms.TextInput(attrs={"autocomplete": "organization"}),
            "message": forms.Textarea(
                attrs={"rows": 5, "placeholder": "Tell me about your interest"}
            ),
        }

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("website"):
            raise ValidationError("Your submission could not be accepted.")
        return cleaned
