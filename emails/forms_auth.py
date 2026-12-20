"""Password reset form that sends the reset link in the branded email template."""
from django.contrib.auth.forms import PasswordResetForm
from django.urls import reverse

from .services import send_one_branded


class BrandedPasswordResetForm(PasswordResetForm):
    def send_mail(self, subject_template_name, email_template_name, context,
                  from_email, to_email, html_email_template_name=None):
        user = context['user']
        url = '{}://{}{}'.format(
            context['protocol'], context['domain'],
            reverse('password_reset_confirm', kwargs={'uidb64': context['uid'], 'token': context['token']}),
        )
        send_one_branded(
            to=to_email,
            subject='Reset your Kasi Algorithms password',
            preheader='Use the link inside to choose a new password.',
            heading='Reset your password',
            greeting=f"Hi {user.first_name or user.get_username()},",
            message=('We received a request to reset the password for your Kasi Algorithms account.\n\n'
                     'Click the button below to choose a new password. The link can only be used once.\n\n'
                     "If you didn't ask for this, you can safely ignore this email. Your password won't change."),
            button_text='Choose a new password',
            button_url=url,
        )
