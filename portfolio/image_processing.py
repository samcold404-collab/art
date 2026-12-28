"""Shared image processing for uploads while retaining the original file."""

from io import BytesIO
from pathlib import Path

from django.core.files.base import ContentFile
from django.core.exceptions import ValidationError
from PIL import Image, ImageOps


def validate_upload_size(upload):
    limit = 10 * 1024 * 1024
    if getattr(upload, "size", 0) > limit:
        raise ValidationError("Images must be 10 MB or smaller.")


class OptimizedImageMixin:
    image_field_pairs = ()
    max_image_dimensions = (2400, 2400)

    def save(self, *args, **kwargs):
        pending_pairs = []
        for source_field, optimized_field in self.image_field_pairs:
            source = getattr(self, source_field)
            optimized = getattr(self, optimized_field)
            if source and (not source._committed or not optimized):
                pending_pairs.append((source_field, optimized_field))

        super().save(*args, **kwargs)

        if not pending_pairs:
            return

        for source_field, optimized_field in pending_pairs:
            source = getattr(self, source_field)
            with source.open("rb") as source_file:
                with Image.open(source_file) as opened_image:
                    image = ImageOps.exif_transpose(opened_image)
                    if "A" in image.getbands() or "transparency" in image.info:
                        image = image.convert("RGBA")
                    else:
                        image = image.convert("RGB")
                    image.thumbnail(self.max_image_dimensions, Image.Resampling.LANCZOS)
                    output = BytesIO()
                    image.save(output, format="WEBP", quality=84, method=6)

            optimized = getattr(self, optimized_field)
            filename = f"{Path(source.name).stem}.webp"
            optimized.save(filename, ContentFile(output.getvalue()), save=False)

        super().save(update_fields=[field for _, field in pending_pairs])
