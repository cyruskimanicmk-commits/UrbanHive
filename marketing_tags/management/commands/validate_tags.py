"""
Django management command to validate marketing tag configurations.
"""
from django.core.management.base import BaseCommand, CommandError
from django.core.exceptions import ValidationError
from marketing_tags.models import MarketingTagConfig


class Command(BaseCommand):
    help = "Validate all marketing tag configurations"

    def add_arguments(self, parser):
        parser.add_argument(
            "--environment",
            type=str,
            choices=["development", "staging", "production"],
            help="Filter by environment",
        )
        parser.add_argument(
            "--tag-type",
            type=str,
            help="Filter by tag type",
        )
        parser.add_argument(
            "--active-only",
            action="store_true",
            help="Only check active configurations",
        )

    def handle(self, *args, **options):
        environment = options.get("environment")
        tag_type = options.get("tag_type")
        active_only = options.get("active_only", False)

        queryset = MarketingTagConfig.objects.all()

        if environment:
            queryset = queryset.filter(environment=environment)

        if tag_type:
            queryset = queryset.filter(tag_type=tag_type)

        if active_only:
            queryset = queryset.filter(is_active=True)

        total_count = queryset.count()

        if total_count == 0:
            self.stdout.write(self.style.WARNING("No tag configurations found."))
            return

        self.stdout.write(f"Validating {total_count} tag configuration(s)...\n")

        valid_count = 0
        invalid_count = 0
        errors = []

        for config in queryset:
            try:
                config.full_clean()
                config.is_valid()
                valid_count += 1
                self.stdout.write(
                    self.style.SUCCESS(
                        f"✓ {config.name} ({config.get_tag_type_display()} - "
                        f"{config.get_environment_display()})"
                    )
                )
            except ValidationError as e:
                invalid_count += 1
                error_msg = f"✗ {config.name} ({config.get_tag_type_display()} - {config.get_environment_display()}): {', '.join(e.messages)}"
                self.stdout.write(self.style.ERROR(error_msg))
                errors.append(error_msg)

        self.stdout.write("\n" + "=" * 60)
        self.stdout.write(f"Total: {total_count}")
        self.stdout.write(self.style.SUCCESS(f"Valid: {valid_count}"))
        self.stdout.write(self.style.ERROR(f"Invalid: {invalid_count}"))

        if invalid_count > 0:
            self.stdout.write("\nErrors:")
            for error in errors:
                self.stdout.write(self.style.ERROR(f"  - {error}"))
            raise CommandError(f"Validation failed: {invalid_count} invalid configuration(s)")

