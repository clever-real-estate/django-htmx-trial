from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

USERS = [
    {"username": "reviewer", "password": "reviewer", "email": "reviewer@example.com"},
    {
        "username": "admin",
        "password": "admin",
        "email": "admin@example.com",
        "is_staff": True,
        "is_superuser": True,
    },
]


class Command(BaseCommand):
    help = "Create local review users (idempotent)."

    def handle(self, *args, **options):
        User = get_user_model()
        for spec in USERS:
            username = spec["username"]
            password = spec["password"]
            extras = {k: v for k, v in spec.items() if k not in {"username", "password"}}
            user, created = User.objects.get_or_create(username=username, defaults=extras)
            user.set_password(password)
            for k, v in extras.items():
                setattr(user, k, v)
            user.save()
            verb = "created" if created else "updated"
            self.stdout.write(self.style.SUCCESS(f"  {verb}: {username}/{password}"))
