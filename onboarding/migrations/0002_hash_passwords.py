from django.contrib.auth.hashers import identify_hasher, make_password
from django.db import migrations, models


def hash_existing_passwords(apps, schema_editor):
    UserAccount = apps.get_model("onboarding", "UserAccount")
    for user in UserAccount.objects.all().iterator():
        try:
            identify_hasher(user.password_hash)
        except ValueError:
            user.password_hash = make_password(user.password_hash)
            user.save(update_fields=["password_hash"])


class Migration(migrations.Migration):
    dependencies = [
        ("onboarding", "0001_initial"),
    ]

    operations = [
        migrations.RenameField(
            model_name="useraccount",
            old_name="password_credential",
            new_name="password_hash",
        ),
        migrations.RunPython(hash_existing_passwords),
        migrations.AlterField(
            model_name="useraccount",
            name="password_hash",
            field=models.CharField(max_length=128),
        ),
    ]
