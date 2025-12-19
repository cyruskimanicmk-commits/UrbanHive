from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group, Permission


ROLES = [
    "Web Admin",
    "Sales",
    "Compliance",
    "Finance",
    "Ops",
]


class Command(BaseCommand):
    help = "Create baseline roles/groups and assign generic permissions"

    def handle(self, *args, **options):
        for role in ROLES:
            group, created = Group.objects.get_or_create(name=role)
            if created:
                self.stdout.write(self.style.SUCCESS(f"Created group: {role}"))
        # Optionally map model perms; left minimal to avoid over-permissioning by default
        self.stdout.write(self.style.SUCCESS("Roles bootstrap complete."))


