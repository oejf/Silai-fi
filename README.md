# Silai-Fi Backend

## Configuration

Install backend dependencies with `pip install -r requirements.txt`.

Set these environment variables before running Django:

- `DJANGO_SECRET_KEY`: a unique Django secret key.
- `DB_PASSWORD`: the password for the local PostgreSQL user configured in `config/settings.py`.
- `DJANGO_ALLOWED_HOSTS`: comma-separated allowed hosts; defaults include the Android emulator host.

In PowerShell, for example:

```powershell
$env:DJANGO_SECRET_KEY = "your-generated-secret-key"
$env:DB_PASSWORD = "your-database-password"
$env:DJANGO_DEBUG = "true"
```

Do not commit real credentials.
`DJANGO_DEBUG` defaults to `false`; enable it only for local development.

## Onboarding API

- `POST /api/auth/register/` and `POST /api/auth/login/` return a signed bearer token that expires after seven days.
- `POST /api/onboarding/selfie/` accepts a multipart `selfie` image and requires `Authorization: Bearer <token>`.
- `GET /api/onboarding/status/` requires the same bearer token and returns verification status and the masked locality label.

Run database migrations with `python manage.py migrate` after configuring PostgreSQL.
For Android emulator testing, run the API with `python manage.py runserver 0.0.0.0:8000`.
