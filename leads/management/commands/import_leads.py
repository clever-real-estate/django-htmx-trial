from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from leads.importer import import_csv


class Command(BaseCommand):
    help = "Import leads from a CSV file (idempotent on external_id)."

    def add_arguments(self, parser):
        parser.add_argument(
            "path",
            nargs="?",
            default=str(Path(settings.BASE_DIR) / "leads.csv"),
            help="Path to CSV. Defaults to leads.csv in project root.",
        )

    def handle(self, *args, path: str, **options):
        csv_path = Path(path)
        if not csv_path.exists():
            raise CommandError(f"CSV file not found: {csv_path}")

        stats = import_csv(csv_path)

        self.stdout.write(self.style.SUCCESS("Import complete."))
        self.stdout.write(f"  rows seen:              {stats.rows_seen}")
        self.stdout.write(f"  raw leads created:      {stats.raw_created}")
        self.stdout.write(f"  raw leads updated:      {stats.raw_updated}")
        self.stdout.write(f"  leads created:          {stats.leads_created}")
        self.stdout.write(f"  leads updated:          {stats.leads_updated}")
        self.stdout.write(f"  skipped (no ext id):    {stats.skipped_no_external_id}")
