from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from app.accounts.models import AuthAuditLog


class Command(BaseCommand):
    help = "Delete authentication audit log records older than the retention window."

    def add_arguments(self, parser):
        parser.add_argument(
            "--days",
            type=int,
            default=None,
            help=(
                "Retention window in days "
                "(default: AUDIT_LOG_RETENTION_DAYS setting or 90)."
            ),
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Report how many records would be deleted without deleting them.",
        )

    def handle(self, *args, **options):
        days = options["days"]
        if days is None:
            days = int(getattr(settings, "AUDIT_LOG_RETENTION_DAYS", 90))
        if days < 1:
            raise CommandError("--days must be a positive integer.")

        cutoff = timezone.now() - timedelta(days=days)
        queryset = AuthAuditLog.objects.filter(timestamp__lt=cutoff)
        count = queryset.count()

        if options["dry_run"]:
            self.stdout.write(
                self.style.WARNING(
                    f"[dry-run] {count} audit log record(s) older than "
                    f"{days} day(s) would be deleted."
                )
            )
            return

        deleted, _ = queryset.delete()
        self.stdout.write(
            self.style.SUCCESS(
                f"Deleted {deleted} audit log record(s) older than {days} day(s)."
            )
        )
