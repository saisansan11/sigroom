"""
การตั้งค่า Django ของระบบจองห้อง
ค่าที่เปลี่ยนตามเครื่อง/หน่วยงานอ่านจากไฟล์ .env (ดู .env.example) — ห้ามเขียน secret ในไฟล์นี้
"""
import os
import sys
import warnings
from pathlib import Path

from dotenv import load_dotenv

from django.core.exceptions import ImproperlyConfigured

from .security import (
    DEV_SECRET_KEY,
    client_ip_configuration_warning,
    password_reset_email_configuration_warning,
    secret_key_configuration_error,
    secure_configuration_warning,
)

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

# --- พื้นฐาน ---------------------------------------------------------------
SITE_NAME = "SIGROOM"
SITE_NAME_TH = "ระบบจองห้อง รร.ส.สส."
PUBLIC_BASE_URL = os.environ.get("PUBLIC_BASE_URL", "").strip().rstrip("/")
WEBPUSH_VAPID_PUBLIC_KEY = os.environ.get("WEBPUSH_VAPID_PUBLIC_KEY", "").strip()
WEBPUSH_VAPID_PRIVATE_KEY = os.environ.get("WEBPUSH_VAPID_PRIVATE_KEY", "").strip()
WEBPUSH_VAPID_SUBJECT = os.environ.get("WEBPUSH_VAPID_SUBJECT", "").strip()
PUBLIC_LODGING_RATE_WINDOW_SECONDS = int(os.environ.get("PUBLIC_LODGING_RATE_WINDOW_SECONDS", "900"))
PUBLIC_LODGING_RATE_PHONE_LIMIT = int(os.environ.get("PUBLIC_LODGING_RATE_PHONE_LIMIT", "3"))
PUBLIC_LODGING_RATE_CLIENT_LIMIT = int(os.environ.get("PUBLIC_LODGING_RATE_CLIENT_LIMIT", "8"))
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", DEV_SECRET_KEY)
# Cloud Run ตั้ง K_SERVICE ให้ทุก service container — ล้มทันทีแทนที่จะรันด้วยค่าสำรองที่อยู่ใน repo
_secret_key_error = secret_key_configuration_error(SECRET_KEY, bool(os.environ.get("K_SERVICE")))
if _secret_key_error:
    raise ImproperlyConfigured(_secret_key_error)
DEBUG = os.environ.get("DJANGO_DEBUG", "0") == "1"
ALLOWED_HOSTS = [h for h in os.environ.get("DJANGO_ALLOWED_HOSTS", "127.0.0.1,localhost").split(",") if h]
CSRF_TRUSTED_ORIGINS = [
    origin.strip()
    for origin in os.environ.get("CSRF_TRUSTED_ORIGINS", "").split(",")
    if origin.strip()
]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.postgres",
    "django_htmx",
    "storages",
    "allauth",
    "allauth.account",
    "allauth.socialaccount",
    "allauth.socialaccount.providers.google",
    # แอปของระบบ (modular monolith — SRS NF-15)
    "accounts",
    "resources",
    "bookings",
    "approvals",
    "notifications",
    "audit",
    "usage",
    "reports",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "audit.middleware.AuditActorMiddleware",
    "accounts.middleware.MustChangePasswordMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "allauth.account.middleware.AccountMiddleware",
    "accounts.middleware.LodgingStudentScopeMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "django_htmx.middleware.HtmxMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "notifications.context_processors.navigation_counts",
            ],
        },
    },
]

# --- ฐานข้อมูล: PostgreSQL เท่านั้น (ต้องมี extension btree_gist — SRS FR-09) ---
db_host = os.environ.get("DB_HOST", "127.0.0.1")
db_port = "" if db_host.startswith("/cloudsql/") else os.environ.get("DB_PORT", "5432")
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ.get("DB_NAME", "ogn_room"),
        "USER": os.environ.get("DB_USER", "postgres"),
        "PASSWORD": os.environ.get("DB_PASSWORD", ""),
        "HOST": db_host,
        "PORT": db_port,
        "CONN_MAX_AGE": int(os.environ.get("DB_CONN_MAX_AGE", "60")),
        "CONN_HEALTH_CHECKS": True,
        "OPTIONS": {"connect_timeout": 3},  # ไม่ให้คำสั่งค้างนานเมื่อฐานข้อมูลยังไม่เปิด
    }
}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# --- ผู้ใช้ -----------------------------------------------------------------
AUTH_USER_MODEL = "accounts.User"
AUTHENTICATION_BACKENDS = ["accounts.backends.UsernameOrEmailBackend"]
ALLOWED_EMAIL_DOMAIN = os.environ.get("ALLOWED_EMAIL_DOMAIN", "signalschool.ac.th")
LOGIN_URL = "/accounts/login/"
LOGIN_REDIRECT_URL = "/start/"
GOOGLE_OAUTH_CLIENT_ID = os.environ.get("GOOGLE_OAUTH_CLIENT_ID", "").strip()
GOOGLE_OAUTH_CLIENT_SECRET = os.environ.get("GOOGLE_OAUTH_CLIENT_SECRET", "").strip()
GOOGLE_LOGIN_ENABLED = bool(GOOGLE_OAUTH_CLIENT_ID and GOOGLE_OAUTH_CLIENT_SECRET)
SOCIALACCOUNT_PROVIDERS = {"google": {
    "APP": {"client_id": GOOGLE_OAUTH_CLIENT_ID, "secret": GOOGLE_OAUTH_CLIENT_SECRET},
    "SCOPE": ["openid", "email", "profile"],
    "AUTH_PARAMS": {"hd": ALLOWED_EMAIL_DOMAIN, "prompt": "select_account"},
    "OAUTH_PKCE_ENABLED": True,
}}
SOCIALACCOUNT_LOGIN_ON_GET = False
SOCIALACCOUNT_AUTO_SIGNUP = False
SOCIALACCOUNT_STORE_TOKENS = False
SOCIALACCOUNT_EMAIL_AUTHENTICATION = False
SOCIALACCOUNT_EMAIL_AUTHENTICATION_AUTO_CONNECT = False
SOCIALACCOUNT_ADAPTER = "accounts.social.SchoolGoogleAdapter"
ACCOUNT_ADAPTER = "accounts.social.NoSignupAccountAdapter"
ACCOUNT_EMAIL_VERIFICATION = "none"
ACCOUNT_EMAIL_NOTIFICATIONS = False
# ใช้ backend เดิมเท่านั้น: allauth social login เรียก Django login ได้โดยไม่เปิด password backend อีกทาง
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 12}},  # SR-05
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",  # SR-12
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
]

# --- อีเมล / Self-Service Password Reset -----------------------------------
# Production ต้องใช้ backend ที่ส่งอีเมลจริงและเก็บ EMAIL_HOST_PASSWORD ใน secret.
# ห้ามใช้ console backend บน production เพราะ reset token จะปรากฏใน application logs.
EMAIL_BACKEND = os.environ.get(
    "EMAIL_BACKEND",
    "django.core.mail.backends.smtp.EmailBackend",
).strip()
EMAIL_HOST = os.environ.get("EMAIL_HOST", "").strip()
EMAIL_PORT = int(os.environ.get("EMAIL_PORT", "587"))
EMAIL_HOST_USER = os.environ.get("EMAIL_HOST_USER", "").strip()
EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = os.environ.get("EMAIL_USE_TLS", "1") == "1"
EMAIL_USE_SSL = os.environ.get("EMAIL_USE_SSL", "0") == "1"
EMAIL_TIMEOUT = int(os.environ.get("EMAIL_TIMEOUT", "10"))
DEFAULT_FROM_EMAIL = os.environ.get(
    "DEFAULT_FROM_EMAIL",
    "SIGROOM <noreply@signalschool.ac.th>",
).strip()
PASSWORD_RESET_TIMEOUT = int(os.environ.get("PASSWORD_RESET_TIMEOUT", "3600"))
if EMAIL_USE_TLS and EMAIL_USE_SSL:
    raise ValueError("EMAIL_USE_TLS และ EMAIL_USE_SSL ห้ามเปิดพร้อมกัน")
email_warning = password_reset_email_configuration_warning(DEBUG, EMAIL_BACKEND, EMAIL_HOST)
if email_warning:
    warnings.warn(email_warning, RuntimeWarning, stacklevel=2)

# --- ภาษา/เวลา (SRS NF-07) --------------------------------------------------
LANGUAGE_CODE = "th"
TIME_ZONE = "Asia/Bangkok"
USE_I18N = True
USE_TZ = True

# --- ไฟล์ static -----------------------------------------------------------
STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
# STATIC_ROOT อยู่ใต้ public/ เพื่อให้ Firebase Hosting (public = "public") อัปโหลดไปไว้ที่ /static/ ของ CDN
# ตรงกับ STATIC_URL — ลดภาระ Cloud Run ที่ scale-to-zero (เครื่อง LAN ยังใช้ collectstatic + WhiteNoise เหมือนเดิม)
STATIC_ROOT = BASE_DIR / "public" / "static"
# ไฟล์ชื่อมี hash (cache ได้ 1 ปี) ใช้เมื่อ collectstatic สร้าง manifest แล้ว หรือกำลังรัน collectstatic อยู่
# ถ้ายังไม่เคย collectstatic (เครื่อง dev/LAN ที่เพิ่งดึงโค้ด) ใช้แบบเดิมแทน เว็บจะไม่ล้มเป็น 500 ทั้งเว็บ
_USE_STATIC_MANIFEST = (STATIC_ROOT / "staticfiles.json").exists() or "collectstatic" in sys.argv
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"
        if _USE_STATIC_MANIFEST
        else "whitenoise.storage.CompressedStaticFilesStorage"
    },
}

# --- ไฟล์ media (รูปห้อง — งาน v6-c) ----------------------------------------
# Cloud Run เก็บไฟล์บนดิสก์ไม่ได้ถาวร (หายเมื่อ restart) จึงต้องแยก 3 กรณีตามแผน v6-plan-antigravity.md งาน C1:
#   1) มี env GS_BUCKET_NAME            → ใช้ Google Cloud Storage เป็น storage ของ media ทั้งหมด
#   2) ไม่มี env และ DEBUG=True (dev)   → ใช้ FileSystemStorage เดิม (ค่า default ด้านบน) ครบวงจร
#   3) ไม่มี env และ DEBUG=False (prod ที่ infra ยังไม่พร้อม) → ปิดการอัปโหลดรูปด้วย flag เดียว
# ห้ามกระจายเงื่อนไข DEBUG/env นี้ไปที่อื่น — ทุกจุด (admin/service) อ่านค่า ROOM_PHOTO_UPLOAD_ENABLED นี้เท่านั้น
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"
GS_BUCKET_NAME = os.environ.get("GS_BUCKET_NAME", "").strip()

if GS_BUCKET_NAME:
    # กรณี 1: production ที่ทำ C5 (infra) เสร็จแล้ว — เสิร์ฟรูปจาก GCS โดยตรง
    STORAGES["default"] = {"BACKEND": "storages.backends.gcloud.GoogleCloudStorage"}
    GS_DEFAULT_ACL = None  # bucket ใช้ uniform bucket-level access (C5) ห้ามส่ง ACL รายไฟล์ มิฉะนั้นอัปโหลด error
    GS_QUERYSTRING_AUTH = False  # เสิร์ฟ URL สาธารณะตรง ๆ — ค่า default (signed URL) ใช้ไม่ได้เพราะไม่มี private key บน Cloud Run
    GS_FILE_OVERWRITE = False  # ค่า default ของ django-storages เขียนทับไฟล์ชื่อซ้ำทันที ต่างจาก FileSystemStorage ของ Django
    ROOM_PHOTO_UPLOAD_ENABLED = True
elif DEBUG:
    # กรณี 2: dev ในเครื่อง — ใช้ FileSystemStorage เดิมที่ตั้งไว้ใน STORAGES ด้านบน
    ROOM_PHOTO_UPLOAD_ENABLED = True
else:
    # กรณี 3: production ที่ยังไม่ได้ตั้งค่า C5 — ปิดอัปโหลดเด็ดขาด ห้ามปล่อยให้รูปตกลง FileSystemStorage บน Cloud Run
    ROOM_PHOTO_UPLOAD_ENABLED = False

# --- ความปลอดภัย session/cookie (SRS SR-11 & Cloud Migration Gate) ------------
SESSION_COOKIE_HTTPONLY = True
DJANGO_SECURE_RAW = os.environ.get("DJANGO_SECURE")
DJANGO_SECURE = (DJANGO_SECURE_RAW if DJANGO_SECURE_RAW is not None else ("0" if DEBUG else "1")) == "1"

# Firebase Hosting CDN ส่งผ่านเฉพาะ cookie ที่ชื่อ __session
SESSION_COOKIE_NAME = os.environ.get("SESSION_COOKIE_NAME", "__session" if DJANGO_SECURE else "sessionid")
SESSION_COOKIE_SAMESITE = "Lax" if DJANGO_SECURE else "Strict"
# Local OAuth testing needs Lax; production policy remains the existing Lax setting.
if DEBUG and os.environ.get("DJANGO_DEV_OAUTH_SAMESITE", "") == "Lax":
    SESSION_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_AGE = 12 * 60 * 60  # 12 ชั่วโมง (SR-05)

# จัดเก็บ CSRF Token ใน Session เมื่อเปิดโหมด Secure/Cloud
CSRF_USE_SESSIONS = DJANGO_SECURE
CSRF_COOKIE_SAMESITE = "Lax" if DJANGO_SECURE else "Strict"

# Reverse Proxy & SSL Headers สำหรับ Cloud Run / Firebase Hosting
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
USE_X_FORWARDED_HOST = True

# IP จริงของผู้ใช้ (ใช้ใน audit log และตัวจำกัดคำขอที่พักจากบุคคลทั่วไป)
# ค่าแรกสุดของ X-Forwarded-For ผู้ใช้ใส่เองได้ จึงต้องบอกระบบว่าเชื่อค่าจากตรงไหน
# ตรวจค่าที่ถูกต้องได้จากหน้า /ops/client-ip/ (เฉพาะผู้ดูแลระบบ) แล้วตั้งอย่างใดอย่างหนึ่ง:
# - CLIENT_IP_HEADER: ชื่อ header ที่แพลตฟอร์มเขียนทับเองทุกครั้ง (ผู้ใช้ปลอมไม่ได้)
# - TRUSTED_PROXY_HOPS: นับจากขวาของ X-Forwarded-For กี่ตำแหน่ง (0 = ไม่เชื่อ header ใช้ REMOTE_ADDR)
# เว้นว่างทั้งคู่ = ยังไม่ได้ยืนยัน: ระบบใช้วิธีเดิม (ปลอมได้) และแสดงคำเตือนตอนเริ่มระบบ
CLIENT_IP_HEADER = os.environ.get("CLIENT_IP_HEADER", "").strip()
_trusted_proxy_hops = os.environ.get("TRUSTED_PROXY_HOPS", "").strip()
TRUSTED_PROXY_HOPS = int(_trusted_proxy_hops) if _trusted_proxy_hops else None

# จำกัดจำนวนครั้งที่ใส่รหัสผ่านผิดที่หน้า login (นับใน window แบบเลื่อน)
# - USER_IP: ชื่อผู้ใช้เดียวกันจาก IP เดียวกัน · USER: ชื่อผู้ใช้เดียวกันจากทุก IP · IP: IP เดียวกันทุกชื่อผู้ใช้
# USER ตั้งสูงกว่า USER_IP เพื่อไม่ให้คนอื่นล็อกบัญชีเราได้ง่าย แต่ยังกันการสุ่มรหัสที่เปลี่ยน IP หนี
LOGIN_THROTTLE_WINDOW_SECONDS = int(os.environ.get("LOGIN_THROTTLE_WINDOW_SECONDS", "900"))
LOGIN_THROTTLE_USER_IP_LIMIT = int(os.environ.get("LOGIN_THROTTLE_USER_IP_LIMIT", "5"))
LOGIN_THROTTLE_USER_LIMIT = int(os.environ.get("LOGIN_THROTTLE_USER_LIMIT", "20"))
LOGIN_THROTTLE_IP_LIMIT = int(os.environ.get("LOGIN_THROTTLE_IP_LIMIT", "30"))

security_warning = secure_configuration_warning(DEBUG, DJANGO_SECURE_RAW)
if security_warning:
    warnings.warn(security_warning, RuntimeWarning, stacklevel=2)
client_ip_warning = client_ip_configuration_warning(DEBUG, CLIENT_IP_HEADER, TRUSTED_PROXY_HOPS)
if client_ip_warning:
    warnings.warn(client_ip_warning, RuntimeWarning, stacklevel=2)
SESSION_COOKIE_SECURE = DJANGO_SECURE
CSRF_COOKIE_SECURE = DJANGO_SECURE
SECURE_SSL_REDIRECT = DJANGO_SECURE
SECURE_HSTS_SECONDS = 31536000 if DJANGO_SECURE else 0

# --- Log ---------------------------------------------------------------
# ค่าเริ่มต้นของ Django จะไม่ส่ง error ไปที่ไหนเลยเมื่อ DEBUG=0 (ส่งแค่อีเมลซึ่งไม่ได้ตั้งไว้)
# ต้องส่งเข้า console (stdout/stderr) เสมอ เพราะ Cloud Run เก็บ log จาก stdout/stderr
# ให้อัตโนมัติ — ไม่มีข้อมูลลับหลุดไปให้ผู้ใช้เห็น (แค่บันทึกไว้ดูฝั่งแอดมิน)
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
        },
    },
    "root": {
        "handlers": ["console"],
        "level": "INFO",
    },
    "loggers": {
        "django.request": {
            "handlers": ["console"],
            "level": "ERROR",
            "propagate": False,
        },
    },
}

# --- กฎการจองค่าเริ่มต้น (SRS ข้อ 5; ค่ารายห้องอยู่ใน ResourceRule) ------------
BOOKING_SLOT_MINUTES = 15  # ช่วงเวลาขั้นต่ำของการเลือกเวลา (SRS 12.2)
