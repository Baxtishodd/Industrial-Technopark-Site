import re

from django import forms
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

from .models import ContactSubmission


class ContactInquiryForm(forms.ModelForm):
    website = forms.CharField(required=False, widget=forms.HiddenInput, label='')

    class Meta:
        model = ContactSubmission
        fields = ['name', 'email', 'phone', 'message']

    def clean_website(self):
        value = self.cleaned_data.get('website', '')
        if value:
            raise ValidationError(_('Invalid submission.'))
        return value

    def clean_phone(self):
        value = self.cleaned_data.get('phone', '').strip()
        if value and not re.fullmatch(r'[0-9+()\-\s]{5,50}', value):
            raise ValidationError(_('Enter a valid phone number.'))
        return value

    def clean_message(self):
        value = self.cleaned_data['message'].strip()
        if len(value) < 10:
            raise ValidationError(_('Message must contain at least 10 characters.'))
        if len(value) > 4000:
            raise ValidationError(_('Message cannot exceed 4000 characters.'))
        return value
