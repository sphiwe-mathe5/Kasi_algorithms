import re

from django import forms
from django.core.exceptions import ValidationError
from django.core.validators import validate_email


class ComposeEmailForm(forms.Form):
    recipients = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'rows': 2, 'placeholder': 'jane@example.com, john@example.com'}),
        help_text='Separate addresses with commas or new lines. Each person receives their own copy.',
    )
    send_to_all_users = forms.BooleanField(
        required=False, label='Also send to every registered user with an email address',
    )
    subject = forms.CharField(max_length=200)
    preheader = forms.CharField(
        max_length=150, required=False,
        help_text='Optional preview text shown next to the subject in the inbox.',
    )
    heading = forms.CharField(max_length=150, required=False)
    greeting = forms.CharField(
        max_length=100, required=False, initial='Hi there,',
        help_text='Use {name} to insert the user\'s first name (registered users only).',
    )
    message = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 12}),
        help_text='Plain text. Blank lines start a new paragraph; links become clickable.',
    )
    button_text = forms.CharField(max_length=60, required=False)
    button_url = forms.URLField(required=False)
    signature = forms.CharField(max_length=100, required=False, initial='The Kasi Algorithms Team')

    def clean_recipients(self):
        raw = self.cleaned_data.get('recipients', '')
        addresses, invalid = [], []
        for addr in (a.strip() for a in re.split(r'[,;\s]+', raw)):
            if not addr:
                continue
            try:
                validate_email(addr)
            except ValidationError:
                invalid.append(addr)
                continue
            if addr.lower() not in (a.lower() for a in addresses):
                addresses.append(addr)
        if invalid:
            raise ValidationError('Invalid email address(es): %s' % ', '.join(invalid))
        return addresses

    def clean(self):
        cleaned = super().clean()
        if not cleaned.get('recipients') and not cleaned.get('send_to_all_users'):
            if 'recipients' not in self.errors:
                self.add_error('recipients', 'Add at least one recipient or tick "send to every registered user".')
        if bool(cleaned.get('button_text')) != bool(cleaned.get('button_url')):
            self.add_error('button_url', 'Fill in both the button text and the button link, or leave both empty.')
        return cleaned
