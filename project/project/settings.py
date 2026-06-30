import os
from pathlib import Path

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# 1. XAVFSIZLIK: Serverda DEBUG har doim False bo'lishi shart!
# Mahalliy kompyuterda True bo'lishi uchun (.env fayldan o'qiydi)
DEBUG = os.getenv('DJANGO_DEBUG', 'False') == 'True'

# 2. XAVFSIZLIK: Secret keyni hech qachon kod ichida ochiq qoldirmang
SECRET_KEY = os.getenv('DJANGO_SECRET_KEY', 'serverga-o-rnatiladigan-maxfiy-kalit-bu-yerga-yoziladi')

# 3. ALLOWED_HOSTS: Serveringiz domeni yoki IP manzilini kiriting
# "*" belgisini qoldirish serverda xavfli hisoblanadi.
ALLOWED_HOSTS = os.getenv('DJANGO_ALLOWED_HOSTS', 'yourdomain.com,127.0.0.1,localhost').split(',')


# Application definition

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'drf_yasg',
    'app'
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    # Serverda static fayllarni to'g'ri ulash uchun (masalan, WhiteNoise ishlatsangiz)
    # 'whitenoise.middleware.WhiteNoiseMiddleware', 
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'project.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'project.wsgi.application'

AUTH_USER_MODEL = 'app.User'

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ),
    'DEFAULT_PERMISSION_CLASSES': (
        'rest_framework.permissions.IsAuthenticated',
    ),
}

SWAGGER_SETTINGS = {
    'DEFAULT_MODEL_RENDERING': 'example',
}

FIREBASE_CREDENTIALS_PATH = str(BASE_DIR / 'texnopark.json')

# 4. DATABASE: Server uchun PostgreSQL yoki MySQL tavsiya etiladi.
# Hozircha SQLite qoldirildi, lekin serverda uzoq muddatli loyihalar uchun mos emas.
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}


# 5. PASSWORD VALIDATION: Serverda parollar xavfsizligini ta'minlash uchun bularni yoqing!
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


# Internationalization
LANGUAGE_CODE = 'uz'
TIME_ZONE = 'Asia/Tashkent'
USE_I18N = True
USE_TZ = True


# 6. STATIC VE MEDIA: Serverda static fayllarni yig'ish joyi
STATIC_URL = 'static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'  # Server uchun qo'shildi (python manage.py collectstatic buyrug'i uchun)

MEDIA_URL = 'media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# 7. HTTPS va XAVFSIZLIK SOZLAMALARI (Agar SSL sertifikatingiz bo'lsa yoqing):
# SECURE_SSL_REDIRECT = True
# SESSION_COOKIE_SECURE = True
# CSRF_COOKIE_SECURE = True