from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import User
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.conf import settings
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from emails.services import send_one_branded
from django.template.loader import render_to_string
from .models import Post
from .forms import PostForm, ContactForm
from .models import ContactMessage
from django.core.cache import cache
import logging

logger = logging.getLogger(__name__)
from django.urls import reverse
import random



from django.views.generic import (
    ListView,
    DetailView,
    CreateView,
    UpdateView,
    DeleteView
)
from .models import Post


def index(request):
    posts = Post.objects.all()
    context = {
        'posts': posts,
        'RECAPTCHA_PUBLIC_KEY': settings.RECAPTCHA_PUBLIC_KEY,
    }
    return render(request, 'core/index.html', context)


class PostListView(ListView):
    model = Post
    template_name = 'core/index.html' 
    context_object_name = 'posts'
    ordering = ['-date_posted']
    paginate_by = 8


class UserPostListView(LoginRequiredMixin, ListView):
    model = Post
    template_name = 'core/user_posts.html'
    context_object_name = 'posts'
    paginate_by = 8

    def dispatch(self, request, *args, **kwargs):

        username = self.kwargs.get('username')
        user = get_object_or_404(User, username=username)

        
        if request.user != user:
            return redirect('subscribe')  

        return super().dispatch(request, *args, **kwargs)

    def get_queryset(self):
        user = get_object_or_404(User, username=self.kwargs.get('username'))
        return Post.objects.filter(author=user).order_by('-date_posted')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = get_object_or_404(User, username=self.kwargs.get('username'))
        context['profile'] = user.profile

        return context

class PostDetailView(DetailView):
    model = Post
    template_name = 'core/post_detail.html'
    context_object_name = 'object'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        post = self.object

        all_other_videos = Post.objects.filter(image__isnull=False).exclude(
            pk=post.pk)

        random_suggested_videos = random.sample(list(all_other_videos),
                                                min(6, len(all_other_videos)))

        context['random_suggested_videos'] = random_suggested_videos

        return context

class PostCreateView(LoginRequiredMixin, CreateView):
    model = Post
    form_class = PostForm
    template_name = 'core/post_form.html'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def post(self, request, *args, **kwargs):
        self.object = None
        post_form = self.get_form()
        return self.handle_post_form(post_form)

    def handle_post_form(self, form):
        if form.is_valid():
            return self.form_valid(form)
        else:
            return self.form_invalid(form)

    def form_valid(self, form):
        user = self.request.user
        form.instance.author = user

        messages.success(self.request, 'Your post has been created!')
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('post-detail', kwargs={'pk': self.object.pk})


class PostUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Post
    fields = ['title', 'content', 'image' ]

    def form_valid(self, form):
        form.instance.author = self.request.user
        return super().form_valid(form)

    def test_func(self):
        post = self.get_object()
        if self.request.user == post.author:
            return True
        return False


class PostDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = Post
    success_url = '/'

    def test_func(self):
        post = self.get_object()
        if self.request.user == post.author:
            return True
        return False


def subscribe(request):
    if request.method == 'POST':

        profile = request.user.profile
        profile.is_paid = True
        profile.save()
        messages.success(request, 'You have successfully subscribed to the paid plan!')
        return redirect('profile')
    return render(request, 'core/subscribe.html')


def contact(request):
    return render(request, 'core/contact.html')

def about(request):
    return render(request, 'core/about.html')

def terms(request):
    return render(request, 'core/terms.html')



CONTACT_LIMIT_PER_HOUR = 5


def _client_ip(request):
    forwarded = request.META.get('HTTP_X_FORWARDED_FOR', '')
    return forwarded.split(',')[0].strip() if forwarded else request.META.get('REMOTE_ADDR', '')


def nazire(request):
    """Founder portfolio page with a working "Get in touch" form."""
    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            if data['website']:
                # Honeypot was filled in: almost certainly a bot. Pretend it worked.
                messages.success(request, "Thanks! Your message has been sent.")
                return redirect(reverse('nazire') + '#contact')

            key = f"contact-form:{_client_ip(request)}"
            sent_count = cache.get(key, 0)
            if sent_count >= CONTACT_LIMIT_PER_HOUR:
                messages.error(request, "You've sent a few messages already. Please try again in an hour, or email me directly.")
                return redirect(reverse('nazire') + '#contact')
            cache.set(key, sent_count + 1, 60 * 60)

            contact = ContactMessage.objects.create(
                name=data['name'], email=data['email'],
                subject=data['subject'], message=data['message'],
            )
            try:
                send_one_branded(
                    to=settings.CONTACT_EMAIL,
                    subject=f"Portfolio enquiry: {data['subject'] or 'New message'} (from {data['name']})",
                    preheader=data['message'][:100],
                    heading='New message from your portfolio',
                    message=(f"Name: {data['name']}\nEmail: {data['email']}\n"
                             f"Subject: {data['subject'] or '-'}\n\n{data['message']}\n\n"
                             "Reply to this email to answer them directly."),
                    reply_to=[data['email']],
                    signature='Your website',
                    request=request,
                )
                contact.email_sent = True
                contact.save(update_fields=['email_sent'])
            except Exception:
                # The message is already saved, so the visitor still gets a success
                # message; it can be read in the admin under "Contact messages".
                logger.exception('Could not email contact message %s', contact.pk)

            messages.success(request, "Thanks! Your message has been sent. I'll get back to you soon.")
            return redirect(reverse('nazire') + '#contact')
    else:
        form = ContactForm()
    return render(request, 'core/nazire.html', {'form': form})
    
def enquire(request):
    if request.method == 'POST':
        email = (request.POST.get('email') or '').strip()
        try:
            validate_email(email)
        except ValidationError:
            messages.error(request, 'Please enter a valid email address.')
            return redirect('index')

        try:
            send_one_branded(
                to=settings.ADMIN_EMAIL,
                subject=f'New subscriber: {email}',
                heading='New newsletter subscriber',
                message=f'{email} just subscribed on the website.',
                reply_to=[email],
                signature='Your website',
                request=request,
            )
            send_one_branded(
                to=email,
                subject="You're subscribed to Kasi Algorithms",
                preheader='Thanks for subscribing. Here is what to expect.',
                heading="You're on the list!",
                greeting='Hi there,',
                message=('Thank you for subscribing to Kasi Algorithms.\n\n'
                         "We'll keep you posted on new products, insights on AI and software, "
                         "and what we're building for African businesses and communities."),
                button_text='Visit our website',
                button_url=settings.SITE_URL,
                request=request,
            )
        except Exception:
            logger.exception('Could not send subscription emails for %s', email)
            messages.error(request, "We couldn't send your confirmation email right now. Please try again later.")
            return redirect('index')

        messages.success(request, 'Thank you for subscribing, a confirmation email has been sent!')
        return redirect('index')

    return redirect('index')


def optout(request):
    if request.method == 'POST':
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        email = request.POST.get('email')
        phone_number = request.POST.get('phone_number')
        message = request.POST.get('message')

        
        full_name = f"{first_name or ''} {last_name or ''}".strip()
        try:
            send_one_branded(
                to=settings.ADMIN_EMAIL,
                subject=f'New enquiry from {full_name}',
                heading='New enquiry from the website',
                message=(f"Name: {full_name}\nEmail: {email}\nPhone: {phone_number or '-'}\n\n{message or ''}\n\n"
                         "Reply to this email to answer them directly."),
                reply_to=[email] if email else None,
                signature='Your website',
                request=request,
            )
        except Exception:
            logger.exception('Could not email enquiry from %s', email)
            messages.error(request, "We couldn't send your enquiry right now. Please email us directly.")
            return redirect('index')

        # Notify the user
        messages.success(request, 'Your enquiry has been received. We will send you an email soon.')
        
        return redirect('index')  # Redirect to home after form submission

    return redirect('index')  # If not a POST request, redirect to index or another appropriate page
