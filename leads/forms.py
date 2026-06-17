from django import forms

from .models import LeadStatus


class StatusChangeForm(forms.Form):
    to_status = forms.ChoiceField(choices=LeadStatus.choices)
    note = forms.CharField(required=False, max_length=1000, widget=forms.Textarea)
