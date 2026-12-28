import csv
from io import BytesIO, StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from .models import (
    Artwork,
    ArtworkImage,
    ContactMessage,
    Education,
    Skill,
    SiteProfile,
)

LOCAL_TEST_STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
    },
}


@override_settings(STORAGES=LOCAL_TEST_STORAGES, USE_B2=False)
class ImportArtworkCommandTests(TestCase):
    columns = [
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
    ]

    def setUp(self):
        self.temporary_directory = TemporaryDirectory(prefix="artwork-import-test-")
        self.addCleanup(self.temporary_directory.cleanup)
        self.project_root = Path(self.temporary_directory.name)
        self.source_directory = self.project_root / "artwork" / "source"
        self.source_directory.mkdir(parents=True)
        self.media_root = self.project_root / "media"
        self.csv_path = self.project_root / "artworks.csv"
        self._write_source_image()
        self._write_csv()
        settings_override = override_settings(
            BASE_DIR=self.project_root,
            MEDIA_ROOT=self.media_root,
        )
        settings_override.enable()
        self.addCleanup(settings_override.disable)

    def _write_source_image(self):
        image_path = self.source_directory / "sample-art.jpg"
        Image.new("RGB", (24, 16), (120, 50, 180)).save(image_path, format="JPEG")

    def _write_csv(self, *, description="Imported description"):
        with self.csv_path.open("w", encoding="utf-8", newline="") as csv_file:
            writer = csv.writer(csv_file)
            writer.writerow(self.columns)
            writer.writerow(
                [
                    "sample-art.jpg",
                    "Sample Art",
                    "Painting",
                    "Painting, visual storytelling",
                    description,
                    "",
                    "",
                    "",
                    "Available",
                    "yes",
                    "1",
                ]
            )

    def test_dry_run_does_not_create_records_or_media(self):
        output = StringIO()

        call_command("import_artworks", str(self.csv_path), dry_run=True, stdout=output)

        self.assertIn("DRY RUN CREATED row 2", output.getvalue())
        self.assertIn("created=1, updated=0, skipped=0, missing=0", output.getvalue())
        self.assertEqual(Artwork.objects.count(), 0)
        self.assertEqual(ArtworkImage.objects.count(), 0)
        self.assertEqual(Skill.objects.count(), 0)
        self.assertFalse(self.media_root.exists())

    def test_import_repeats_without_duplicates_and_preserves_admin_edits(self):
        call_command("import_artworks", str(self.csv_path), verbosity=0)
        artwork = Artwork.objects.get(title="Sample Art")
        artwork.description = "Admin description"
        artwork.estimated_price_ksh = "1250.00"
        artwork.save()

        call_command("import_artworks", str(self.csv_path), verbosity=0)

        artwork.refresh_from_db()
        self.assertEqual(Artwork.objects.count(), 1)
        self.assertEqual(ArtworkImage.objects.count(), 1)
        self.assertEqual(artwork.description, "Admin description")
        self.assertEqual(artwork.estimated_price_ksh, 1250)
        image = artwork.primary_image
        self.assertTrue(image.image.storage.exists(image.image.name))
        self.assertTrue(
            image.image_optimized.storage.exists(image.image_optimized.name)
        )

    def test_overwrite_replaces_populated_fields_and_blank_values(self):
        call_command("import_artworks", str(self.csv_path), verbosity=0)
        artwork = Artwork.objects.get(title="Sample Art")
        artwork.description = "Admin description"
        artwork.estimated_price_ksh = "1250.00"
        artwork.save()
        self._write_csv(description="Updated source description")

        call_command("import_artworks", str(self.csv_path), overwrite=True, verbosity=0)

        artwork.refresh_from_db()
        self.assertEqual(artwork.description, "Updated source description")
        self.assertIsNone(artwork.estimated_price_ksh)


@override_settings(STORAGES=LOCAL_TEST_STORAGES, USE_B2=False)
class CopyMediaToB2CommandTests(TestCase):
    def setUp(self):
        self.temporary_directory = TemporaryDirectory(prefix="media-copy-test-")
        self.addCleanup(self.temporary_directory.cleanup)
        self.media_root = Path(self.temporary_directory.name)
        (self.media_root / "artworks").mkdir()
        (self.media_root / "artworks" / "sample.webp").write_bytes(b"image-data")

    def test_dry_run_reports_files_without_uploading(self):
        output = StringIO()
        with override_settings(USE_B2=True, MEDIA_ROOT=self.media_root):
            with patch(
                "portfolio.management.commands.copy_media_to_b2.storages"
            ) as storage_registry:
                storage = storage_registry.__getitem__.return_value
                storage.exists.return_value = False

                call_command("copy_media_to_b2", dry_run=True, stdout=output)

        self.assertIn("WOULD COPY artworks/sample.webp", output.getvalue())
        self.assertIn("would copy=1, skipped=0", output.getvalue())
        storage.bucket.Object.assert_not_called()

    def test_copy_preserves_relative_object_name(self):
        output = StringIO()
        with override_settings(USE_B2=True, MEDIA_ROOT=self.media_root):
            with patch(
                "portfolio.management.commands.copy_media_to_b2.storages"
            ) as storage_registry:
                storage = storage_registry.__getitem__.return_value
                storage.exists.return_value = False
                upload = storage.bucket.Object.return_value.upload_fileobj
                uploaded_bytes = []
                upload.side_effect = lambda file: uploaded_bytes.append(file.read())

                call_command("copy_media_to_b2", stdout=output)

        storage.bucket.Object.assert_called_once_with("artworks/sample.webp")
        self.assertEqual(uploaded_bytes, [b"image-data"])
        self.assertIn("copied=1, skipped=0", output.getvalue())


@override_settings(STORAGES=LOCAL_TEST_STORAGES, USE_B2=False)
class SeedCommandTests(TestCase):
    def test_seed_is_repeatable_and_keeps_admin_edits(self):
        with TemporaryDirectory(prefix="manahil-seed-test-") as media_root:
            with override_settings(MEDIA_ROOT=media_root):
                call_command("seed", verbosity=0)
                profile = SiteProfile.objects.get(pk=1)
                artwork = Artwork.objects.get(seed_key="chains-and-voices")
                profile.name = "An admin edit"
                profile.save()
                artwork.title = "An edited artwork title"
                artwork.save()

                call_command("seed", verbosity=0)

                self.assertEqual(SiteProfile.objects.count(), 1)
                self.assertEqual(
                    SiteProfile.objects.get(pk=1).name, "An admin edit"
                )
                self.assertTrue(SiteProfile.objects.get(pk=1).photo_optimized)
                self.assertEqual(
                    Artwork.objects.get(seed_key="chains-and-voices").title,
                    "An edited artwork title",
                )
                self.assertEqual(Artwork.objects.count(), 7)
                self.assertEqual(Education.objects.count(), 6)
                self.assertEqual(
                    Artwork.objects.get(seed_key="climate-mural").status,
                    Artwork.SaleStatus.NOT_FOR_SALE,
                )
                self.assertEqual(ContactMessage.objects.count(), 0)
                self.assertEqual(ArtworkImage.objects.count(), 7)
                for image in ArtworkImage.objects.select_related("artwork"):
                    self.assertTrue(image.image.storage.exists(image.image.name))
                    self.assertTrue(
                        image.image_optimized.storage.exists(
                            image.image_optimized.name
                        )
                    )


@override_settings(STORAGES=LOCAL_TEST_STORAGES, USE_B2=False)
class ImageOptimizationTests(TestCase):
    def test_artwork_upload_keeps_original_and_creates_webp_copy(self):
        output = BytesIO()
        Image.new("RGBA", (32, 24), (124, 58, 237, 128)).save(output, format="PNG")
        with TemporaryDirectory(prefix="manahil-image-test-") as media_root:
            with override_settings(MEDIA_ROOT=media_root):
                artwork = Artwork.objects.create(
                    title="Upload test", category=Artwork.Category.DRAWING
                )
                profile = SiteProfile.objects.create(
                    photo=SimpleUploadedFile(
                        "profile.png",
                        output.getvalue(),
                        content_type="image/png",
                    ),
                    logo=SimpleUploadedFile(
                        "logo.png",
                        output.getvalue(),
                        content_type="image/png",
                    ),
                )
                image = ArtworkImage.objects.create(
                    artwork=artwork,
                    image=SimpleUploadedFile(
                        "sample.png", output.getvalue(), content_type="image/png"
                    ),
                )

                self.assertTrue(image.image.storage.exists(image.image.name))
                self.assertTrue(
                    image.image_optimized.storage.exists(image.image_optimized.name)
                )
                self.assertTrue(profile.photo.storage.exists(profile.photo.name))
                self.assertTrue(
                    profile.photo_optimized.storage.exists(profile.photo_optimized.name)
                )
                self.assertTrue(profile.logo.storage.exists(profile.logo.name))
                self.assertTrue(
                    profile.logo_optimized.storage.exists(profile.logo_optimized.name)
                )
                with image.image_optimized.open("rb") as optimized_file:
                    with Image.open(optimized_file) as optimized:
                        self.assertEqual(optimized.format, "WEBP")
                        self.assertEqual(optimized.size, (32, 24))


@override_settings(SECURE_SSL_REDIRECT=False)
class AdminSmokeTests(TestCase):
    def test_admin_content_pages_are_available_to_staff(self):
        user = get_user_model().objects.create_superuser(
            username="portfolio-admin",
            email="admin@example.com",
            password="test-password",
        )
        self.client.force_login(user)

        for page_name in (
            "admin:index",
            "admin:portfolio_siteprofile_changelist",
            "admin:portfolio_artwork_changelist",
            "admin:portfolio_experience_changelist",
            "admin:portfolio_contactmessage_changelist",
        ):
            with self.subTest(page=page_name):
                response = self.client.get(reverse(page_name))
                self.assertEqual(response.status_code, 200)


@override_settings(
    SECURE_SSL_REDIRECT=False,
    STORAGES=LOCAL_TEST_STORAGES,
    USE_B2=False,
)
class PublicPageTests(TestCase):
    def setUp(self):
        media_directory = TemporaryDirectory(prefix="manahil-public-test-")
        self.addCleanup(media_directory.cleanup)
        media_settings = self.settings(MEDIA_ROOT=media_directory.name)
        media_settings.enable()
        self.addCleanup(media_settings.disable)
        call_command("seed", verbosity=0)

    def test_main_public_pages_and_gallery_render(self):
        for page_name in ("home", "about", "experience", "hire_me", "gallery"):
            with self.subTest(page=page_name):
                response = self.client.get(reverse(page_name))
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, "Manahil Mohamed")

    def test_home_and_gallery_show_seeded_artwork(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, "Chains and Voices")

        gallery = self.client.get(reverse("gallery"))
        self.assertContains(gallery, "Plant a Tree")
        self.assertContains(gallery, 'id="gallery"')
        self.assertContains(gallery, 'id="gallery-data"')
        self.assertContains(gallery, 'three@0.160.0/build/three.module.js')

    def test_gallery_embeds_ordered_artwork_records_for_mount_gallery(self):
        with self.settings(ALLOWED_HOSTS=["gallery.example"]):
            response = self.client.get(
                reverse("gallery"), HTTP_HOST="gallery.example"
            )
        items = response.context["artworks"]
        self.assertEqual(len(items), 7)
        self.assertEqual(
            [item["title"] for item in items[:3]],
            ["Chains and Voices", "The Elder", "The Walk"],
        )
        item = items[0]
        self.assertEqual(
            set(item),
            {
                "id",
                "title",
                "image",
                "category",
                "skills",
                "description",
                "price",
                "size",
                "year",
                "status",
                "interestUrl",
            },
        )
        self.assertEqual(
            item["image"],
            "/media/artworks/optimized/chains-and-voices.webp",
        )
        self.assertNotIn("gallery.example", item["image"])
        self.assertIn("gallery.example/gallery/", item["interestUrl"])
        self.assertIn(f"/gallery/{item['id']}/interest/", item["interestUrl"])

    def test_home_selected_artwork_is_clickable_and_has_details_data(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, 'data-artwork-id="')
        self.assertContains(response, 'class="selected-artwork-image"')
        self.assertContains(response, 'id="home-artwork-data"')

    def test_artwork_interest_page_preselects_piece_and_saves_message(self):
        artwork = Artwork.objects.get(seed_key="chains-and-voices")
        response = self.client.get(
            reverse("artwork_interest", args=[artwork.pk])
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, artwork.title)

        form = response.context["form"]
        self.assertTrue(form.initial["form_started_at"])
        response = self.client.post(
            reverse("artwork_interest", args=[artwork.pk]),
            {
                "name": "Form Visitor",
                "email": "form-visitor@example.com",
                "organisation": "",
                "message": "Interested in this artwork.",
                "website": "",
                "form_started_at": int(__import__("time").time()) - 5,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Your enquiry")
        message = ContactMessage.objects.get(email="form-visitor@example.com")
        self.assertEqual(message.artwork, artwork)

    def test_nested_page_asset_urls_are_root_relative(self):
        response = self.client.get(reverse("about"))
        self.assertContains(response, 'href="/static/portfolio/css/theme.css"')
        self.assertContains(response, 'src="/media/profile/optimized/profile-photo.webp"')

    def test_hire_form_saves_and_emails_message(self):
        response = self.client.get(reverse("hire_me"))
        started_at = int(response.context["form"].initial["form_started_at"])
        payload = {
            "name": "Test Visitor",
            "email": "visitor@example.com",
            "organisation": "Test Organisation",
            "message": "I would like to discuss an art facilitation opportunity.",
            "website": "",
            "form_started_at": started_at - 4,
        }

        response = self.client.post(reverse("hire_me"), payload)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Message sent")
        message = ContactMessage.objects.latest("pk")
        self.assertEqual(message.name, "Test Visitor")
        self.assertEqual(message.message_type, ContactMessage.MessageType.GENERAL)

    def test_hire_honeypot_rejected(self):
        response = self.client.post(
            reverse("hire_me"),
            {
                "name": "Spam Sender",
                "email": "spam@example.com",
                "organisation": "",
                "message": "Spam",
                "website": "https://spam.example",
                "form_started_at": "1",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            ContactMessage.objects.filter(email="spam@example.com").exists()
        )

    def test_gallery_data_lists_visible_artworks(self):
        response = self.client.get(reverse("gallery_data"))
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertGreaterEqual(len(payload["artworks"]), 3)
        artwork = payload["artworks"][0]
        self.assertIn("title", artwork)
        self.assertIn("image", artwork)
        self.assertTrue(artwork["image"].startswith("/media/"))

    def test_intro_data_contains_seeded_name_and_marked_artwork(self):
        response = self.client.get(reverse("intro_data"))
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["name"], "Manahil Mohamed")
        self.assertGreaterEqual(len(payload["artworks"]), 3)

    def test_artwork_interest_saves_piece_and_message(self):
        artwork = Artwork.objects.get(seed_key="chains-and-voices")
        response = self.client.post(
            reverse("artwork_interest", args=[artwork.pk]),
            {
                "name": "Art Visitor",
                "email": "art-visitor@example.com",
                "organisation": "",
                "message": "I would like to enquire about this piece.",
                "website": "",
                "form_started_at": int(__import__("time").time()) - 5,
            },
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["ok"])
        message = ContactMessage.objects.latest("pk")
        self.assertEqual(message.artwork, artwork)
        self.assertEqual(message.message_type, ContactMessage.MessageType.ARTWORK)
