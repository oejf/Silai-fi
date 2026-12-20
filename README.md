# Silai-Fi Backend

## Configuration

Set these environment variables before running Django:

- `DJANGO_SECRET_KEY`: a unique Django secret key.
- `DB_PASSWORD`: the password for the local PostgreSQL user configured in `config/settings.py`.

In PowerShell, for example:

```powershell
$env:DJANGO_SECRET_KEY = "your-generated-secret-key"
$env:DB_PASSWORD = "your-database-password"
```

Do not commit real credentials.
