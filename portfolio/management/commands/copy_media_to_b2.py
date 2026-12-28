from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.core.files.storage import storages


class Command(BaseCommand):
    help = "Copy existing files from MEDIA_ROOT to Backblaze B2 without changing file names."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Report files that would be copied without uploading them.",
        )

    def handle(self, *args, **options):
        if not settings.USE_B2:
            raise CommandError("Enable USE_B2 before copying local media to B2.")

        media_root = Path(settings.MEDIA_ROOT)
        if not media_root.is_dir():
            raise CommandError(f"Local media directory does not exist: {media_root}")

        storage = storages["default"]
        copied = 0
        skipped = 0
        for path in sorted(media_root.rglob("*")):
            if not path.is_file():
                continue

            key = path.relative_to(media_root).as_posix()
            if storage.exists(key):
                skipped += 1
                self.stdout.write(f"SKIPPED {key}: already exists in B2")
                continue

            if options["dry_run"]:
                copied += 1
                self.stdout.write(f"WOULD COPY {key}")
                continue

            with path.open("rb") as source_file:
                storage.bucket.Object(key).upload_fileobj(source_file)
            copied += 1
            self.stdout.write(self.style.SUCCESS(f"COPIED {key}"))

        action = "would copy" if options["dry_run"] else "copied"
        self.stdout.write(
            f"Summary: {action}={copied}, skipped={skipped}"
        )
