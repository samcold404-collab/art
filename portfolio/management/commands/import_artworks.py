import csv
import hashlib
from decimal import Decimal, InvalidOperation
from pathlib import Path

from django.conf import settings
from django.core.files import File
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from portfolio.models import Artwork, ArtworkImage, Skill


REQUIRED_COLUMNS = {
    "filename",
    "title",
    "category",
    "skills",
    "description",
    "size",
    "year",
    "price_ksh",
    "status",
    "published",
    "order",
}


class RowProblem(Exception):
    """A single CSV row cannot be imported safely."""


class Command(BaseCommand):
    help = (
        "Import artwork metadata and images from a CSV file. "
        "By default, existing admin content is preserved."
    )

    def add_arguments(self, parser):
        parser.add_argument("csv_file", type=Path)
        parser.add_argument("--overwrite", action="store_true")
        parser.add_argument("--dry-run", action="store_true")

    def handle(self, *args, **options):
        csv_path = options["csv_file"]
        if not csv_path.is_absolute():
            csv_path = Path.cwd() / csv_path
            if not csv_path.exists():
                csv_path = settings.BASE_DIR / options["csv_file"]
        if not csv_path.is_file():
            raise CommandError(f"CSV file not found: {csv_path}")

        try:
            with csv_path.open("r", encoding="utf-8-sig", newline="") as csv_file:
                reader = csv.DictReader(csv_file)
                fieldnames = set(reader.fieldnames or ())
                missing_columns = REQUIRED_COLUMNS - fieldnames
                if missing_columns:
                    missing = ", ".join(sorted(missing_columns))
                    raise CommandError(f"CSV is missing required columns: {missing}")
                rows = list(reader)
        except (OSError, UnicodeError, csv.Error) as error:
            raise CommandError(f"Could not read CSV file {csv_path}: {error}") from error

        source_root = settings.BASE_DIR / "artwork"
        counts = {"created": 0, "updated": 0, "skipped": 0, "missing": 0}
        prefix = "DRY RUN " if options["dry_run"] else ""
        for row_number, row in enumerate(rows, start=2):
            filename = (row.get("filename") or "").strip()
            title = (row.get("title") or "").strip()
            if not filename or not title:
                counts["skipped"] += 1
                self.stdout.write(
                    self.style.WARNING(
                        f"{prefix}SKIPPED row {row_number}: filename and title are required"
                    )
                )
                continue

            source_matches = sorted(
                path
                for path in source_root.rglob(filename)
                if path.is_file() and path.name.casefold() == filename.casefold()
            )
            if not source_matches:
                counts["missing"] += 1
                self.stdout.write(
                    self.style.WARNING(f"{prefix}MISSING row {row_number}: {filename}")
                )
                continue
            if len(source_matches) > 1:
                counts["skipped"] += 1
                locations = ", ".join(str(path.relative_to(source_root)) for path in source_matches)
                self.stdout.write(
                    self.style.WARNING(
                        f"{prefix}SKIPPED row {row_number}: ambiguous image {filename} "
                        f"({locations})"
                    )
                )
                continue

            try:
                values = self._parse_row(row, row_number)
                artwork, match_reason = self._find_artwork(title, filename)
                if artwork is None:
                    result, details = self._create_artwork(
                        values,
                        source_matches[0],
                        dry_run=options["dry_run"],
                    )
                else:
                    result, details = self._update_artwork(
                        artwork,
                        values,
                        source_matches[0],
                        overwrite=options["overwrite"],
                        dry_run=options["dry_run"],
                    )
                    details.insert(0, f"matched by {match_reason}")
            except RowProblem as error:
                counts["skipped"] += 1
                self.stdout.write(
                    self.style.WARNING(
                        f"{prefix}SKIPPED row {row_number} ({filename}): {error}"
                    )
                )
                continue

            counts[result] += 1
            label = result.upper()
            detail_text = f" ({'; '.join(details)})" if details else ""
            output = f'{prefix}{label} row {row_number}: "{title}"{detail_text}'
            if result == "created":
                self.stdout.write(self.style.SUCCESS(output))
            elif result == "updated":
                self.stdout.write(self.style.SUCCESS(output))
            else:
                self.stdout.write(output)

        summary = ", ".join(f"{key}={value}" for key, value in counts.items())
        self.stdout.write(f"{prefix}Summary: {summary}")

    def _parse_row(self, row, row_number):
        category_value = (row.get("category") or "").strip()
        category_lookup = {
            label.casefold(): value for value, label in Artwork.Category.choices
        }
        category_lookup.update({value.casefold(): value for value, _ in Artwork.Category.choices})
        category = category_lookup.get(category_value.casefold())
        if not category:
            raise RowProblem(f"unknown category {category_value!r}")

        status_text = (row.get("status") or "").strip()
        status_lookup = {
            label.casefold(): value for value, label in Artwork.SaleStatus.choices
        }
        status_lookup.update({value.casefold(): value for value, _ in Artwork.SaleStatus.choices})
        status = status_lookup.get(status_text.casefold())
        if status_text and status is None:
            raise RowProblem(f"unknown status {status_text!r}")

        published_text = (row.get("published") or "").strip().casefold()
        published_values = {
            "yes": True,
            "true": True,
            "1": True,
            "no": False,
            "false": False,
            "0": False,
        }
        if published_text and published_text not in published_values:
            raise RowProblem(f"published must be yes/no, got {published_text!r}")

        year_text = (row.get("year") or "").strip()
        year = None
        if year_text:
            try:
                year = int(year_text)
                if year < 1:
                    raise ValueError
            except ValueError as error:
                raise RowProblem(f"invalid year {year_text!r}") from error

        price_text = (row.get("price_ksh") or "").strip()
        price = None
        if price_text:
            try:
                price = Decimal(price_text)
                if not price.is_finite() or price < 0:
                    raise InvalidOperation
            except (InvalidOperation, ValueError) as error:
                raise RowProblem(f"invalid price {price_text!r}") from error

        order_text = (row.get("order") or "").strip()
        display_order = None
        if order_text:
            try:
                display_order = int(order_text)
                if display_order < 0:
                    raise ValueError
            except ValueError as error:
                raise RowProblem(f"invalid order {order_text!r}") from error

        skills = [
            skill.strip()
            for skill in (row.get("skills") or "").split(",")
            if skill.strip()
        ]
        return {
            "filename": (row.get("filename") or "").strip(),
            "title": (row.get("title") or "").strip(),
            "category": category,
            "description": (row.get("description") or "").strip(),
            "size": (row.get("size") or "").strip(),
            "year": year,
            "price": price,
            "status": status or "",
            "published": published_values.get(published_text),
            "display_order": display_order,
            "skills": skills,
            "seed_key": Path((row.get("filename") or "").strip()).stem,
        }

    def _find_artwork(self, title, filename):
        matching = {}
        for artwork in Artwork.objects.prefetch_related("images").all():
            if artwork.title.casefold() == title.casefold():
                matching[artwork.pk] = (artwork, "title")
            if artwork.seed_key.casefold() == Path(filename).stem.casefold():
                matching[artwork.pk] = (artwork, "filename")
            for image in artwork.images.all():
                if self._same_source_name(image.image.name, filename):
                    matching[artwork.pk] = (artwork, "filename")

        if len(matching) > 1:
            raise RowProblem(
                "title and filename match different existing artworks; resolve the match in admin"
            )
        if not matching:
            return None, None
        return next(iter(matching.values()))

    @staticmethod
    def _same_source_name(stored_name, filename):
        stored_path = Path(stored_name)
        source_path = Path(filename)
        stored_stem = stored_path.stem.casefold()
        source_stem = source_path.stem.casefold()
        return (
            stored_path.suffix.casefold() == source_path.suffix.casefold()
            and (
                stored_stem == source_stem
                or stored_stem.startswith(f"{source_stem}_")
            )
        )

    def _skill_objects(self, skill_names, *, dry_run, overwrite, artwork=None):
        existing = list(artwork.skills_used.all()) if artwork else []
        if not overwrite and existing:
            return existing, False, [f"kept {len(existing)} existing skills"], []

        resolved = []
        pending_names = []
        for raw_name in skill_names:
            normalized = raw_name.strip().title()
            skill = Skill.objects.filter(name__iexact=normalized).first()
            if skill:
                resolved.append(skill)
            else:
                pending_names.append(normalized)

        if overwrite:
            changed = {skill.pk for skill in existing} != {
                skill.pk for skill in resolved
            } or bool(pending_names)
        else:
            changed = bool(resolved or pending_names)
        detail = []
        if pending_names:
            action = "would add" if dry_run else "added"
            detail.append(f"{action} skills: {', '.join(pending_names)}")
        if not pending_names and resolved:
            detail.append(f"matched {len(resolved)} skills")
        return resolved, changed, detail, pending_names

    @staticmethod
    def _create_missing_skills(resolved, pending_names):
        for name in pending_names:
            skill, _ = Skill.objects.get_or_create(name=name)
            resolved.append(skill)
        return resolved

    def _create_artwork(self, values, image_path, *, dry_run):
        skill_objects, _, skill_details, pending_names = self._skill_objects(
            values["skills"], dry_run=dry_run, overwrite=True
        )
        details = [
            f"image {'would be copied' if dry_run else 'copied'} and optimized",
            *skill_details,
        ]
        if not dry_run:
            display_order = values["display_order"]
            if display_order is None:
                last_order = Artwork.objects.order_by("-display_order").values_list(
                    "display_order", flat=True
                ).first()
                display_order = 0 if last_order is None else last_order + 1
            with transaction.atomic():
                skill_objects = self._create_missing_skills(
                    skill_objects, pending_names
                )
                artwork = Artwork.objects.create(
                    title=values["title"],
                    category=values["category"],
                    description=values["description"],
                    size=values["size"],
                    year=values["year"],
                    estimated_price_ksh=values["price"],
                    status=values["status"],
                    is_visible=(
                        values["published"]
                        if values["published"] is not None
                        else True
                    ),
                    display_order=display_order,
                    seed_key=values["seed_key"],
                )
                artwork.skills_used.set(skill_objects)
                with image_path.open("rb") as image_file:
                    ArtworkImage.objects.create(
                        artwork=artwork,
                        image=File(image_file, name=image_path.name),
                        alt_text=values["title"],
                        display_order=0,
                    )
        return "created", details

    def _update_artwork(self, artwork, values, image_path, *, overwrite, dry_run):
        changes = {}
        attributes = {
            "title": values["title"],
            "category": values["category"],
            "description": values["description"],
            "size": values["size"],
            "year": values["year"],
            "estimated_price_ksh": values["price"],
            "status": values["status"],
            "is_visible": values["published"],
            "display_order": values["display_order"],
        }
        for field, incoming in attributes.items():
            if incoming is None:
                if not overwrite:
                    continue
                if field not in {"year", "estimated_price_ksh", "is_visible", "display_order"}:
                    continue
            if field in {"title", "category"} and not incoming:
                continue
            if overwrite or self._is_empty(getattr(artwork, field)):
                if getattr(artwork, field) != incoming:
                    changes[field] = incoming

        images = list(artwork.images.all())
        image = next(
            (
                existing
                for existing in images
                if self._same_source_name(existing.image.name, image_path.name)
            ),
            None,
        )
        image_change = image is None
        if image:
            image_change = not bool(
                image.image
                and image.image.storage.exists(image.image.name)
                and image.image_optimized
                and image.image_optimized.storage.exists(image.image_optimized.name)
            )
            if overwrite and not image_change:
                image_change = not self._stored_image_matches(image, image_path)

        skill_objects, skills_change, skill_details, pending_names = self._skill_objects(
            values["skills"],
            dry_run=dry_run,
            overwrite=overwrite,
            artwork=artwork,
        )
        details = []
        if changes:
            action = "would fill" if dry_run and not overwrite else (
                "would overwrite" if dry_run else "updated"
            )
            details.append(f"{action} fields: {', '.join(changes)}")
        if image_change:
            details.append(
                "image would be copied/optimized"
                if dry_run
                else "image copied and optimized"
            )
        else:
            details.append("image already present")
        details.extend(skill_details)

        has_changes = bool(changes or image_change or skills_change)
        if dry_run:
            return ("updated" if has_changes else "skipped"), details

        if not has_changes:
            return "skipped", details

        with transaction.atomic():
            skill_objects = self._create_missing_skills(
                skill_objects, pending_names
            )
            for field, value in changes.items():
                setattr(artwork, field, value)
            if changes:
                artwork.save(update_fields=list(changes))
            if skills_change:
                artwork.skills_used.set(skill_objects)
            if image_change:
                if image is None:
                    image = ArtworkImage(
                        artwork=artwork,
                        alt_text=values["title"],
                        display_order=len(images),
                    )
                with image_path.open("rb") as image_file:
                    image.image.save(
                        image_path.name,
                        File(image_file),
                        save=False,
                    )
                image.save()
        return "updated", details

    @staticmethod
    def _is_empty(value):
        return value is None or value == ""

    @staticmethod
    def _stored_image_matches(artwork_image, source_path):
        if (
            not artwork_image.image
            or not artwork_image.image.storage.exists(artwork_image.image.name)
        ):
            return False
        digest = hashlib.sha256()
        with artwork_image.image.open("rb") as stored_file:
            for chunk in iter(lambda: stored_file.read(1024 * 1024), b""):
                digest.update(chunk)
        source_digest = hashlib.sha256()
        with source_path.open("rb") as source_file:
            for chunk in iter(lambda: source_file.read(1024 * 1024), b""):
                source_digest.update(chunk)
        return digest.digest() == source_digest.digest()

