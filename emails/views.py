from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required, user_passes_test
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect, render

from .forms import ComposeEmailForm
from .models import SentEmail
from .services import Recipient, render_email, send_branded_email


def _is_staff(user):
    # login_required runs first, so a signed-in non-staff user gets a 403
    # instead of being bounced back to the login page.
    if not (user.is_active and user.is_staff):
        raise PermissionDenied
    return True


def _collect_recipients(data):
    recipients = {addr.lower(): Recipient(email=addr) for addr in data['recipients']}
    if data.get('send_to_all_users'):
        users = get_user_model().objects.filter(is_active=True).exclude(email='')
        for user in users:
            key = user.email.lower()
            recipients[key] = Recipient(email=user.email, first_name=user.first_name)
    return list(recipients.values())


@login_required
@user_passes_test(_is_staff)
def compose_email(request):
    preview_html = None
    recipient_count = None

    if request.method == 'POST':
        form = ComposeEmailForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            recipients = _collect_recipients(data)

            if request.POST.get('action') == 'send':
                result = send_branded_email(data, recipients, request=request, sent_by=request.user)
                if result.sent:
                    messages.success(request, f'Sent to {len(result.sent)} recipient(s).')
                if result.failed:
                    shown = '; '.join(f'{email}: {err}' for email, err in result.failed[:5])
                    more = f' (and {len(result.failed) - 5} more)' if len(result.failed) > 5 else ''
                    messages.error(request, f'{len(result.failed)} email(s) failed — {shown}{more}')
                if not result.failed:
                    return redirect('compose_email')
            else:
                sample_name = recipients[0].first_name if recipients else ''
                preview_html, _ = render_email(data, request, sample_name)
                recipient_count = len(recipients)
    else:
        form = ComposeEmailForm()

    recent = SentEmail.objects.select_related('sent_by')[:15]
    return render(request, 'emails/compose.html', {
        'form': form,
        'preview_html': preview_html,
        'recipient_count': recipient_count,
        'recent': recent,
    })
