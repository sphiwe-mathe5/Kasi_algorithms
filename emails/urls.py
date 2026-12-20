from django.urls import path
from django.views.generic import RedirectView

from . import views

urlpatterns = [
    path('compose/', views.compose_email, name='compose_email'),
    # Old address, kept so existing links still work.
    path('send/', RedirectView.as_view(pattern_name='compose_email'), name='send_email'),
]
