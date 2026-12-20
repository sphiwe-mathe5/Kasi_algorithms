import os
from pathlib import Path
from decouple import config, Csv
from google.oauth2 import service_account

BASE_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = Path(__file__).resolve().parent

SECRET_KEY = config('SECRET_KEY')
DEBUG = config('DEBUG', default=False, cast=bool)
ALLOWED_HOSTS = [host.strip() for host in config('ALLOWED_HOSTS', default='.up.railway.app,127.0.0.1,localhost,.com').split(',')]
CSRF_TRUSTED_ORIGINS = [o.strip() for o in config('CSRF_TRUSTED_ORIGINS', default='', cast=str).split(',') if o.strip()]

# Railway: automatically trust the service's generated public domain,
# so existing env vars (ALLOWED_HOSTS etc.) don't need to change.
RAILWAY_PUBLIC_DOMAIN = os.environ.get('RAILWAY_PUBLIC_DOMAIN')
if RAILWAY_PUBLIC_DOMAIN:
    ALLOWED_HOSTS.append(RAILWAY_PUBLIC_DOMAIN)
    CSRF_TRUSTED_ORIGINS.append(f'https://{RAILWAY_PUBLIC_DOMAIN}')

# Railway terminates HTTPS at its proxy; trust its forwarded protocol header
# so SECURE_SSL_REDIRECT doesn't cause a redirect loop.
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
ADMIN_PATH = config('ADMIN_PATH')

INSTALLED_APPS = [
    'csp',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'whitenoise.runserver_nostatic',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django_otp',
    'django_otp.plugins.otp_totp',
    'core',
    'submit',
    'emails',
    'crispy_forms',
    'axes',
    #'crispy_bootstrap4',
]

MIDDLEWARE = [
    'csp.middleware.CSPMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django_otp.middleware.OTPMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'axes.middleware.AxesMiddleware',
]

ROOT_URLCONF = 'core.project.urls'



WSGI_APPLICATION = 'core.project.wsgi.application'
ASGI_APPLICATION = 'core.project.asgi.application'


CHANNEL_LAYERS = {
    'default': {
        'BACKEND': 'channels.layers.InMemoryChannelLayer',
    },
}

CRISPY_TEMPLATE_PACK = 'bootstrap4' 


TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]






DATABASES = {
    'default': {
        'ENGINE': config('DATABASE_ENGINE'),
        'NAME': config('DATABASE_NAME'),
        'USER': config('DATABASE_USER'),
        'PASSWORD': config('DATABASE_PASSWORD'),
        'HOST': config('DATABASE_HOST'),
        'PORT': config('DATABASE_PORT'),
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]



LANGUAGE_CODE = 'en-us'

TIME_ZONE = 'Africa/Johannesburg'

TIME_ZONE = 'UTC'

USE_I18N = True

USE_TZ = True

AUTHENTICATION_BACKENDS = [
    'axes.backends.AxesStandaloneBackend',
    'django.contrib.auth.backends.ModelBackend',
]

STATIC_URL = '/static/'
STATICFILES_DIRS = [os.path.join(BASE_DIR, "project/static")]
STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')
STATICFILES_STORAGE = "whitenoise.storage.CompressedManifestStaticFilesStorage"




DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


# Local development (run_local.ps1 sets USE_LOCAL_MEDIA=True): keep uploads on
# disk and skip Google Cloud credentials entirely. Production leaves this False.
USE_LOCAL_MEDIA = config('USE_LOCAL_MEDIA', default=False, cast=bool)

if USE_LOCAL_MEDIA:
    DEFAULT_FILE_STORAGE = 'django.core.files.storage.FileSystemStorage'
    MEDIA_URL = '/media/'
    MEDIA_ROOT = BASE_DIR.parent / 'media'
    UPLOAD_ROOT = MEDIA_ROOT / 'uploads'
else:
    DEFAULT_FILE_STORAGE = 'storages.backends.gcloud.GoogleCloudStorage'
    GS_PROJECT_ID = config('GS_PROJECT_ID')
    GS_BUCKET_NAME = config('GS_BUCKET_NAME')
    MEDIA_ROOT = "media/"
    UPLOAD_ROOT = 'media/uploads'
    MEDIA_URL = config('MEDIA_URL')

def _normalize_private_key(raw):
    """Turn a pasted PEM private key into a clean multi-line PEM string.

    Hosting dashboards (Railway, Vercel) store the key in different shapes:
    real newlines, literal "\\n" sequences (sometimes double-escaped), CRLF,
    or still wrapped in the quotes / trailing comma from the JSON key file.
    """
    key = raw.strip()
    # Drop JSON leftovers: a trailing comma and surrounding quotes.
    key = key.rstrip(',').strip().strip('"').strip("'")
    # Convert escaped newlines (double-escaped first) and CRLF to real newlines.
    key = key.replace('\\\\n', '\n').replace('\\n', '\n')
    key = key.replace('\r\n', '\n').replace('\r', '\n')
    lines = [line.strip() for line in key.split('\n') if line.strip()]
    if (not lines or not lines[0].startswith('-----BEGIN')
            or not lines[-1].startswith('-----END') or not lines[-1].endswith('-----')):
        raise ValueError(
            'GOOGLE_CLOUD_PRIVATE_KEY is not a complete PEM key: it must start with '
            '"-----BEGIN PRIVATE KEY-----" and end with "-----END PRIVATE KEY-----". '
            'Re-copy the "private_key" value from the service account JSON file.'
        )
    return '\n'.join(lines) + '\n'


if not USE_LOCAL_MEDIA:
    GS_CREDENTIALS = service_account.Credentials.from_service_account_info({
        "type": config("GOOGLE_CLOUD_TYPE", default="service_account"),
        "project_id": config("GOOGLE_CLOUD_PROJECT_ID"),
        "private_key_id": config("GOOGLE_CLOUD_PRIVATE_KEY_ID"),
        "private_key": _normalize_private_key(config("GOOGLE_CLOUD_PRIVATE_KEY")),
        "client_email": config("GOOGLE_CLOUD_CLIENT_EMAIL"),
        "client_id": config("GOOGLE_CLOUD_CLIENT_ID"),
        "auth_uri": config("GOOGLE_CLOUD_AUTH_URI", default="https://accounts.google.com/o/oauth2/auth"),
        "token_uri": config("GOOGLE_CLOUD_TOKEN_URI", default="https://oauth2.googleapis.com/token"),
        "auth_provider_x509_cert_url": config("GOOGLE_CLOUD_AUTH_PROVIDER_X509_CERT_URL", default="https://www.googleapis.com/oauth2/v1/certs"),
        "client_x509_cert_url": config("GOOGLE_CLOUD_CLIENT_X509_CERT_URL"),
        "universe_domain": config("GOOGLE_CLOUD_UNIVERSE_DOMAIN", default="googleapis.com")
    })


DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


# SMTP email (same env variable names as before; values are now cast properly
# so that e.g. EMAIL_USE_SSL=False really means "off").
EMAIL_BACKEND = config('EMAIL_BACKEND', default='django.core.mail.backends.smtp.EmailBackend')
EMAIL_HOST = config('EMAIL_HOST')
EMAIL_PORT = config('EMAIL_PORT', cast=int)
EMAIL_HOST_USER = config('EMAIL_HOST_USER')
EMAIL_HOST_PASSWORD = config('EMAIL_HOST_PASSWORD')
EMAIL_USE_SSL = config('EMAIL_USE_SSL', default=False, cast=bool)   # port 465
EMAIL_USE_TLS = config('EMAIL_USE_TLS', default=False, cast=bool)   # port 587
EMAIL_TIMEOUT = config('EMAIL_TIMEOUT', default=20, cast=int)
ADMIN_EMAIL = config('ADMIN_EMAIL')
# Optional: a display name, e.g. "Kasi Algorithms <hello@kasialgorithms.co.za>"
DEFAULT_FROM_EMAIL = config('DEFAULT_FROM_EMAIL', default=ADMIN_EMAIL)
SERVER_EMAIL = DEFAULT_FROM_EMAIL
# Where portfolio "Get in touch" messages go (defaults to ADMIN_EMAIL).
CONTACT_EMAIL = config('CONTACT_EMAIL', default=ADMIN_EMAIL)
# Public site address used for links and the logo inside emails.
SITE_URL = config('SITE_URL', default='https://kasialgorithms.co.za')


SILENCED_SYSTEM_CHECKS = config('SILENCED_SYSTEM_CHECKS', cast=Csv())

AXES_FAILURE_LIMIT = config('AXES_FAILURE_LIMIT', cast=int)

AXES_COOLOFF_TIME = 1

AXES_ONLY_ADMIN_SITE = config('AXES_ONLY_ADMIN_SITE', cast=bool)

AXES_LOCKOUT_TEMPLATE = config('AXES_LOCKOUT_TEMPLATE')

AXES_LOCKOUT_URL = config('AXES_LOCKOUT_URL')
AXES_USERNAME_FORM_FIELD = config('AXES_USERNAME_FORM_FIELD')

AXES_RESET_ON_SUCCESS = config('AXES_RESET_ON_SUCCESS', cast=bool)

AXES_NEVER_LOCKOUT_WHITELIST = config('AXES_NEVER_LOCKOUT_WHITELIST',
                                      cast=bool)
AXES_IP_WHITELIST = config('AXES_IP_WHITELIST', cast=Csv())

AXES_ENABLE_ACCESS_FAILURE_LOG = config('AXES_ENABLE_ACCESS_FAILURE_LOG',
                                        cast=bool)

AXES_RESET_ON_SUCCESS = config('AXES_RESET_ON_SUCCESS', cast=bool)

AXES_LOCKOUT_PARAMETERS = config('AXES_LOCKOUT_PARAMETERS', cast=Csv())


X_FRAME_OPTIONS = 'DENY'
CSRF_COOKIE_SAMESITE = 'Strict'
SESSION_EXPIRE_AT_BROWSER_CLOSE = True


if not DEBUG:
    CSRF_COOKIE_SECURE = True
    CSRF_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SECURE = True
    SECURE_BROWSER_XSS_FILTER = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_HSTS_SECONDS = 15768000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
    SECURE_SSL_REDIRECT = True
    SECURE_REFERRER_POLICY = 'same-origin'
    SECURE_CROSS_ORIGIN_OPENER_POLICY = 'same-origin'
    SESSION_COOKIE_NAME = '__Host-sessionid'
    CSRF_COOKIE_NAME = '__Host-csrftoken'
else:
    
    CSRF_COOKIE_SECURE = False
    CSRF_COOKIE_HTTPONLY = False
    SESSION_COOKIE_SECURE = False
    SECURE_SSL_REDIRECT = False
    SECURE_HSTS_SECONDS = 0

LOGIN_REDIRECT_URL = 'index'
LOGIN_URL = 'login'


# ==========================
# ✅ Content Security Policy
# ==========================
# New django-csp 4.0+ format
CONTENT_SECURITY_POLICY = {
    "DIRECTIVES": {
        "default-src": ("'self'",),

        "script-src": (
            "'self'",
            "'unsafe-inline'",
            "'unsafe-eval'",
            "https://static.cloudflareinsights.com",
            "https://cdnjs.cloudflare.com",  # ✅ allow Font Awesome JS (if used)
        ),

        "style-src": (
            "'self'",
            "'unsafe-inline'",
            "https://fonts.googleapis.com",
            "https://cdnjs.cloudflare.com",  # ✅ allow Font Awesome CSS
            "https://cdn.jsdelivr.net",      # optional — for JSDelivr-based assets
        ),

        "img-src": (
            "'self'",
            "data:",
            "https://*",
        ),

        "font-src": (
            "'self'",
            "https://fonts.gstatic.com",
            "https://cdnjs.cloudflare.com",  # ✅ allow font files from Cloudflare CDN
        ),

        "connect-src": (
            "'self'",
            "https://kasialgorithms.co.za",
            "https://api.kasialgorithms.co.za",
        ),

        "form-action": ("'self'",),
        "frame-ancestors": ("'none'",),
        "object-src": ("'none'",),
        "media-src": ("'self'",),
        "base-uri": ("'self'",),
    }
}

SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
SECURE_CROSS_ORIGIN_OPENER_POLICY = "same-origin"
SECURE_CROSS_ORIGIN_EMBEDDER_POLICY = "require-corp"
SECURE_CROSS_ORIGIN_RESOURCE_POLICY = "same-origin"