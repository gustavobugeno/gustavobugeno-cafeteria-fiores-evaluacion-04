
import os

from django.db import migrations


def create_barista(apps, schema_editor):
    User = apps.get_model("cafeteria", "User")

    password = os.environ.get("BARISTA_PASSWORD")
    if not password:
        raise RuntimeError(
            "Configura BARISTA_PASSWORD antes de ejecutar las migraciones."
        )

    user, created = User.objects.get_or_create(
        username="barista",
        defaults={
            "first_name": "Usuario",
            "last_name": "Barista",
            "email": "barista@fiores.local",
            "role": "barista",
            "is_active": True,
        },
    )

    if created:
        from django.contrib.auth.hashers import make_password

        user.password = make_password(password)
        user.save(update_fields=["password"])


class Migration(migrations.Migration):

    dependencies = [
        ("cafeteria", "0002_alter_user_role"),
    ]

    operations = [
        migrations.RunPython(
            create_barista,
            migrations.RunPython.noop,
        ),
    ]
