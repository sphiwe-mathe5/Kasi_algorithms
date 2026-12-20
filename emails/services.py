"""Sending branded emails through the SMTP server configured in settings."""
import logging
from dataclasses import dataclass, field

from django.conf import settings
from django.core.mail import EmailMultiAlternatives, get_connection
from django.template.loader import render_to_string
from django.templatetags.static import static
import re

from django.utils.html import urlize
from django.utils.safestring import mark_safe
from django.utils.text import normalize_newlines

from .models import SentEmail

logger = logging.getLogger(__name__)

TEMPLATE = 'emails/branded_email.html'


@dataclass
class Recipient:
    email: str
    first_name: str = ''


@dataclass
class SendResult:
    sent: list = field(default_factory=list)
    failed: list = field(default_factory=list)  # (email, error)


def message_to_html(message):
    """Escape plain text, make links clickable and split into paragraphs."""
    # urlize(autoescape=True) escapes everything except the links it creates.
    linked = urlize(normalize_newlines(message).strip(), nofollow=False, autoescape=True)
    paragraphs = [p.strip() for p in re.split(r'\n\s*\n', linked) if p.strip()]
    return mark_safe(''.join(
        '<p style="margin:0 0 16px 0;">%s</p>' % p.replace('\n', '<br>') for p in paragraphs
    ))


def build_context(data, request=None, first_name=''):
    site_url = getattr(settings, 'SITE_URL', '') or (request.build_absolute_uri('/') if request else '')
    site_url = site_url.rstrip('/')
    greeting = (data.get('greeting') or '').replace('{name}', first_name or 'there')
    return {
        'subject': data['subject'],
        'preheader': data.get('preheader', ''),
        'heading': data.get('heading', ''),
        'greeting': greeting,
        'body_html': message_to_html(data['message']),
        'button_text': data.get('button_text', ''),
        'button_url': data.get('button_url', ''),
        'signature': data.get('signature', ''),
        'site_url': site_url or '#',
        'logo_url': f"{site_url}{static('images/KasiAlgo.png')}" if site_url else '',
        'contact_email': settings.ADMIN_EMAIL,
    }


def render_email(data, request=None, first_name=''):
    """Return (html, plain_text) for one recipient."""
    context = build_context(data, request, first_name)
    html = render_to_string(TEMPLATE, context)
    text_parts = [context['heading'], context['greeting'], data['message']]
    if context['button_url']:
        text_parts.append(f"{context['button_text']}: {context['button_url']}")
    text_parts.append(f"Kind regards,\n{context['signature'] or 'The Kasi Algorithms Team'}")
    text = '\n\n'.join(p for p in text_parts if p)
    return html, text


def send_branded_email(data, recipients, request=None, sent_by=None):
    """Send one individual email per recipient over a single SMTP connection."""
    result = SendResult()
    from_email = settings.DEFAULT_FROM_EMAIL
    connection = get_connection(fail_silently=False)
    try:
        connection.open()
    except Exception as exc:  # SMTP login/connection failed: nothing can be sent
        logger.exception('Could not connect to the SMTP server')
        error = f'Could not connect to the mail server: {exc}'
        result.failed = [(r.email, error) for r in recipients]
        SentEmail.objects.bulk_create([
            SentEmail(recipient=r.email, subject=data['subject'], body=data['message'],
                      status=SentEmail.STATUS_FAILED, error=error, sent_by=sent_by)
            for r in recipients
        ])
        return result

    try:
        for recipient in recipients:
            html, text = render_email(data, request, recipient.first_name)
            msg = EmailMultiAlternatives(
                subject=data['subject'], body=text, from_email=from_email,
                to=[recipient.email], reply_to=[settings.ADMIN_EMAIL], connection=connection,
            )
            msg.attach_alternative(html, 'text/html')
            try:
                msg.send()
            except Exception as exc:
                logger.exception('Failed to send email to %s', recipient.email)
                result.failed.append((recipient.email, str(exc)))
                SentEmail.objects.create(recipient=recipient.email, subject=data['subject'], body=text,
                                         status=SentEmail.STATUS_FAILED, error=str(exc), sent_by=sent_by)
            else:
                result.sent.append(recipient.email)
                SentEmail.objects.create(recipient=recipient.email, subject=data['subject'], body=text,
                                         status=SentEmail.STATUS_SENT, sent_by=sent_by)
    finally:
        connection.close()
    return result


def send_one_branded(*, to, subject, message, heading='', greeting='', preheader='',
                     button_text='', button_url='', signature='', reply_to=None, request=None):
    """Send a single email wrapped in the branded template. Raises if sending fails.

    `message` is plain text: it is escaped, links become clickable and blank lines
    start new paragraphs, exactly like emails written on the compose page.
    """
    data = {
        'subject': subject, 'message': message, 'heading': heading, 'greeting': greeting,
        'preheader': preheader, 'button_text': button_text, 'button_url': button_url,
        'signature': signature,
    }
    html, text = render_email(data, request)
    msg = EmailMultiAlternatives(
        subject=subject, body=text, from_email=settings.DEFAULT_FROM_EMAIL,
        to=[to] if isinstance(to, str) else list(to),
        reply_to=reply_to or [settings.ADMIN_EMAIL],
    )
    msg.attach_alternative(html, 'text/html')
    return msg.send(fail_silently=False)
