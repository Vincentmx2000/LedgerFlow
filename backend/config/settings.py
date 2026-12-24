"""
Django settings for LedgerFlow DRF + MySQL 8 (InnoDB) backend.
"""
from datetime import timedelta
from pathlib import Path
import environ

BASE_DIR = Path(__file__).resolve().parent.parent

env = environ.Env(
    DJANGO_DEBUG=(bool, False),
    DJANGO_ALLOWED_HOSTS=(list, ["localhost", "127.0.0.1"]),
    USE_SQLITE_FALLBACK=(bool, False),
    JWT_ACCESS_TOKEN_MINUTES=(int, 60),
    JWT_REFRESH_TOKEN_DAYS=(int, 7),
    SECURE_SSL_REDIRECT=(bool, False),
    SESSION_COOKIE_SECURE=(bool, False),
    CSRF_COOKIE_SECURE=(bool, False),
    ALLOWED_ORIGINS=(list, []),
)

# Load .env file if it exists (never overwrite existing env vars)
env_file = BASE_DIR / ".env"
if env_file.exists():
    environ.Env.read_env(env_file)

# Security
DEBUG = env("DJANGO_DEBUG")
SECRET_KEY = env(
    "DJANGO_SECRET_KEY",
    default="django-insecure-ledgerflow-dev-only-change-in-production" if DEBUG else "",
)
if not SECRET_KEY:
    raise RuntimeError(
        "DJANGO_SECRET_KEY must be set when DJANGO_DEBUG is False."
    )

ALLOWED_HOSTS = list(env("DJANGO_ALLOWED_HOSTS"))

for railway_host_key in ("RAILWAY_PUBLIC_DOMAIN", "RAILWAY_PRIVATE_DOMAIN"):
    railway_host = env(railway_host_key, default="").strip()
    if railway_host and railway_host not in ALLOWED_HOSTS:
        ALLOWED_HOSTS.append(railway_host)

if "healthcheck.railway.app" not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append("healthcheck.railway.app")

# Application definition
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Third-party
    "corsheaders",
    "rest_framework",
    "rest_framework_simplejwt.token_blacklist",
    # Local apps
    "apps.accounts",
    "apps.people",
    "apps.transactions",
    "apps.vaults",
    "apps.split_collections",
    "apps.planner",
    "apps.dashboard",
]

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
# Preserve compatibility with frontend calls lacking trailing slashes
APPEND_SLASH = False

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

# MySQL 8 InnoDB options enforcing strict transactional integrity and UTF-8 MB4
MYSQL_OPTIONS = {
    "charset": "utf8mb4",
    "init_command": (
        "SET default_storage_engine=INNODB, "
        "sql_mode='STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION'"
    ),
}
ssl_ca = env("DB_SSL_CA", default="").strip()
if ssl_ca:
    MYSQL_OPTIONS["ssl"] = {"ca": ssl_ca}

# Database: MySQL 8 (InnoDB) by default.
# Supports (in priority order):
#   1. USE_SQLITE_FALLBACK=True (explicit local dev/testing only)
#   2. DATABASE_URL or Railway's MYSQL_URL
#   3. DB_* vars or Railway's MYSQL* vars (MYSQLDATABASE, MYSQLUSER, MYSQLPASSWORD, MYSQLHOST, MYSQLPORT)
db_url = env("DATABASE_URL", default="").strip() or env("MYSQL_URL", default="").strip()
if env("USE_SQLITE_FALLBACK"):
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }
elif db_url:
    db_cfg = env.db_url_config(db_url)
    if db_cfg.get("ENGINE") == "django.db.backends.mysql":
        db_cfg.setdefault("OPTIONS", {})
        db_cfg["OPTIONS"] = {**MYSQL_OPTIONS, **db_cfg["OPTIONS"]}
    db_cfg.setdefault("CONN_MAX_AGE", 60)
    db_cfg.setdefault("ATOMIC_REQUESTS", False)
    DATABASES = {"default": db_cfg}
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.mysql",
            "NAME": env("DB_NAME", default="") or env("MYSQLDATABASE", default="ledgerflow"),
            "USER": env("DB_USER", default="") or env("MYSQLUSER", default="root"),
            "PASSWORD": env("DB_PASSWORD", default="") or env("MYSQLPASSWORD", default=""),
            "HOST": env("DB_HOST", default="") or env("MYSQLHOST", default="127.0.0.1"),
            "PORT": env("DB_PORT", default="") or env("MYSQLPORT", default="3306"),
            "CONN_MAX_AGE": 60,
            "OPTIONS": MYSQL_OPTIONS,
        }
    }

# Custom User Model
AUTH_USER_MODEL = "accounts.User"

# Password Hashers
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher",
    "django.contrib.auth.hashers.Argon2PasswordHasher",
]

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 6},
    },
]

# Internationalization
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

# Static files (for Django Admin / production WSGI with WhiteNoise)
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Django REST Framework Configuration
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticated",
    ),
    "EXCEPTION_HANDLER": "config.exceptions.ledgerflow_exception_handler",
    "COERCE_DECIMAL_TO_STRING": False,
    "DEFAULT_RENDERER_CLASSES": (
        "rest_framework.renderers.JSONRenderer",
    ),
    "DEFAULT_PARSER_CLASSES": (
        "rest_framework.parsers.JSONParser",
        "rest_framework.parsers.FormParser",
        "rest_framework.parsers.MultiPartParser",
    ),
}

# SimpleJWT Configuration
JWT_SIGNING_KEY = env("JWT_SECRET_KEY", default="") or SECRET_KEY
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=env("JWT_ACCESS_TOKEN_MINUTES")),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=env("JWT_REFRESH_TOKEN_DAYS")),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "UPDATE_LAST_LOGIN": True,
    "ALGORITHM": "HS256",
    "SIGNING_KEY": JWT_SIGNING_KEY,
    "AUTH_HEADER_TYPES": ("Bearer",),
    "USER_ID_FIELD": "id",
    "USER_ID_CLAIM": "id",
}

# CORS Configuration
CORS_ALLOWED_ORIGINS = [
    "https://ledger-flow-six.vercel.app",
    "http://localhost:5173",
    "http://localhost:3000",
    "http://localhost:5000",
    "http://127.0.0.1:5173",
    "http://127.0.0.1:3000",
    "http://127.0.0.1:5000",
]

for env_key in ("CLIENT_URL", "FRONTEND_URL"):
    val = env(env_key, default="").strip().rstrip("/")
    if val and val not in CORS_ALLOWED_ORIGINS:
        CORS_ALLOWED_ORIGINS.append(val)

for origin in env("ALLOWED_ORIGINS"):
    cleaned = origin.strip().rstrip("/")
    if cleaned and cleaned not in CORS_ALLOWED_ORIGINS:
        CORS_ALLOWED_ORIGINS.append(cleaned)

CORS_ALLOWED_ORIGIN_REGEXES = [
    r"^https://ledger-flow[a-z0-9-]*\.vercel\.app$",
]

if DEBUG:
    CORS_ALLOWED_ORIGIN_REGEXES.append(r"^http://(localhost|127\.0\.0\.1)(:\d+)?$")

CORS_ALLOW_CREDENTIALS = True
CORS_ALLOW_HEADERS = [
    "accept",
    "accept-encoding",
    "authorization",
    "content-type",
    "dnt",
    "origin",
    "user-agent",
    "x-csrftoken",
    "x-requested-with",
]
CORS_ALLOW_METHODS = [
    "GET",
    "POST",
    "PUT",
    "PATCH",
    "DELETE",
    "OPTIONS",
]

# Production Security Headers
SECURE_SSL_REDIRECT = env("SECURE_SSL_REDIRECT")
# Never redirect Railway/load-balancer internal HTTP health probes
SECURE_REDIRECT_EXEMPT = [r"^api/health/?$", r"^health/?$", r"^$"]
SESSION_COOKIE_SECURE = env("SESSION_COOKIE_SECURE")
CSRF_COOKIE_SECURE = env("CSRF_COOKIE_SECURE")
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
SECURE_REFERRER_POLICY = "same-origin"
CSRF_TRUSTED_ORIGINS = [
    origin for origin in CORS_ALLOWED_ORIGINS if origin.startswith(("http://", "https://"))
]
_railway_pub = env("RAILWAY_PUBLIC_DOMAIN", default="").strip()
if _railway_pub:
    _railway_origin = f"https://{_railway_pub}"
    if _railway_origin not in CSRF_TRUSTED_ORIGINS:
        CSRF_TRUSTED_ORIGINS.append(_railway_origin)
if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

