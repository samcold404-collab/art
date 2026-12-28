from django.core.validators import FileExtensionValidator, MinValueValidator
from django.db import models

from .image_processing import OptimizedImageMixin, validate_upload_size


class SiteProfile(OptimizedImageMixin, models.Model):
    name = models.CharField("name", max_length=120, default="Manahil Mohamed")
    location = models.CharField("public location", max_length=160, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField("phone number", max_length=40, blank=True)
    whatsapp_number = models.CharField("WhatsApp number", max_length=40, blank=True)
    profile_text = models.TextField("profile", blank=True)
    career_objective = models.TextField(blank=True)
    referees = models.CharField(max_length=240, blank=True, default="Available on request")
    photo = models.ImageField(
        "original profile photo",
        upload_to="profile/originals/",
        blank=True,
        validators=[validate_upload_size, FileExtensionValidator(["jpg", "jpeg", "png", "webp"])],
    )
    photo_optimized = models.ImageField(
        "optimized profile photo", upload_to="profile/optimized/", blank=True
    )
    logo = models.FileField(
        "replacement logo (PNG or WebP)",
        upload_to="profile/logo/",
        blank=True,
        validators=[
            validate_upload_size,
            FileExtensionValidator(["png", "webp"]),
        ],
        help_text="Leave empty to use the supplied brand/logo.svg file.",
    )
    logo_optimized = models.ImageField(
        "optimized replacement logo", upload_to="profile/logo-optimized/", blank=True
    )
    intro_line_one = models.CharField("intro text, line one", max_length=180, blank=True)
    intro_line_two = models.CharField("intro text, line two", max_length=180, blank=True)
    show_location = models.BooleanField("show location publicly", default=True)
    show_email = models.BooleanField("show email publicly", default=True)
    show_phone = models.BooleanField("show phone publicly", default=True)
    show_whatsapp = models.BooleanField("show WhatsApp publicly", default=True)
    updated_at = models.DateTimeField(auto_now=True)

    image_field_pairs = (("photo", "photo_optimized"), ("logo", "logo_optimized"))

    class Meta:
        verbose_name = "site profile"
        verbose_name_plural = "site profile"

    def __str__(self):
        return self.name

    @classmethod
    def get_solo(cls):
        profile, _ = cls.objects.get_or_create(pk=1)
        return profile

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)


class Experience(models.Model):
    role = models.CharField(max_length=180)
    organization = models.CharField(max_length=180, blank=True)
    description = models.TextField(blank=True)
    start_date = models.DateField(blank=True, null=True)
    end_date = models.DateField(blank=True, null=True)
    is_current = models.BooleanField(default=False)
    display_order = models.PositiveIntegerField(default=0)
    seed_key = models.SlugField(max_length=100, blank=True, unique=True, editable=False)

    class Meta:
        ordering = ("display_order", "pk")
        verbose_name = "experience"
        verbose_name_plural = "experience"

    def __str__(self):
        return f"{self.role} — {self.organization}" if self.organization else self.role


class Education(models.Model):
    title = models.CharField("qualification or training", max_length=200, unique=True)
    institution = models.CharField(max_length=200, blank=True)
    details = models.TextField(blank=True)
    completion_date = models.CharField(
        "date or year", max_length=80, blank=True, help_text="Leave blank if unknown."
    )
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ("display_order", "pk")
        verbose_name = "education and training"
        verbose_name_plural = "education and training"

    def __str__(self):
        return self.title


class Language(models.Model):
    name = models.CharField(max_length=100, unique=True)
    proficiency = models.CharField(max_length=100, blank=True)
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ("display_order", "pk")

    def __str__(self):
        return f"{self.name} ({self.proficiency})" if self.proficiency else self.name


class Skill(OptimizedImageMixin, models.Model):
    name = models.CharField(max_length=140, unique=True)
    description = models.CharField(max_length=240, blank=True)
    logo = models.ImageField(
        "original skill logo",
        upload_to="skills/originals/",
        blank=True,
        validators=[
            validate_upload_size,
            FileExtensionValidator(["jpg", "jpeg", "png", "webp"]),
        ],
    )
    logo_optimized = models.ImageField(
        "optimized skill logo", upload_to="skills/optimized/", blank=True
    )
    display_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    image_field_pairs = (("logo", "logo_optimized"),)

    class Meta:
        ordering = ("display_order", "name")

    def __str__(self):
        return self.name


class Tool(OptimizedImageMixin, models.Model):
    name = models.CharField(max_length=140, unique=True)
    description = models.CharField(max_length=240, blank=True)
    logo = models.ImageField(
        "original tool logo",
        upload_to="tools/originals/",
        blank=True,
        validators=[
            validate_upload_size,
            FileExtensionValidator(["jpg", "jpeg", "png", "webp"]),
        ],
    )
    logo_optimized = models.ImageField(
        "optimized tool logo", upload_to="tools/optimized/", blank=True
    )
    display_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    image_field_pairs = (("logo", "logo_optimized"),)

    class Meta:
        ordering = ("display_order", "name")

    def __str__(self):
        return self.name


class Artwork(models.Model):
    class Category(models.TextChoices):
        PAINTING = "painting", "Painting"
        DRAWING = "drawing", "Drawing"
        MURAL = "mural", "Mural"
        DIGITAL = "digital", "Digital"

    class SaleStatus(models.TextChoices):
        AVAILABLE = "available", "Available"
        SOLD = "sold", "Sold"
        NOT_FOR_SALE = "not_for_sale", "Not for sale"

    title = models.CharField(max_length=200)
    category = models.CharField(max_length=20, choices=Category.choices)
    description = models.TextField(blank=True)
    skills_used = models.ManyToManyField(
        Skill, related_name="artworks", blank=True, verbose_name="skills used"
    )
    size = models.CharField(max_length=120, blank=True)
    year = models.PositiveSmallIntegerField(
        blank=True, null=True, validators=[MinValueValidator(1)]
    )
    estimated_price_ksh = models.DecimalField(
        "estimated price (KSh)", max_digits=12, decimal_places=2, blank=True, null=True
    )
    status = models.CharField(
        max_length=20, choices=SaleStatus.choices, blank=True, default=""
    )
    is_visible = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    show_in_intro = models.BooleanField(default=False)
    display_order = models.PositiveIntegerField(default=0)
    seed_key = models.SlugField(max_length=120, blank=True, unique=True, editable=False)

    class Meta:
        ordering = ("display_order", "pk")

    def __str__(self):
        return self.title

    @property
    def primary_image(self):
        return self.images.order_by("display_order", "pk").first()


class ArtworkImage(OptimizedImageMixin, models.Model):
    artwork = models.ForeignKey(Artwork, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField(
        "original artwork image",
        upload_to="artworks/originals/",
        validators=[
            validate_upload_size,
            FileExtensionValidator(["jpg", "jpeg", "png", "webp"]),
        ],
    )
    image_optimized = models.ImageField(
        "optimized artwork image", upload_to="artworks/optimized/", blank=True
    )
    alt_text = models.CharField(max_length=240, blank=True)
    display_order = models.PositiveIntegerField(default=0)

    image_field_pairs = (("image", "image_optimized"),)

    class Meta:
        ordering = ("display_order", "pk")
        verbose_name = "artwork image"
        verbose_name_plural = "artwork images"

    def __str__(self):
        return f"{self.artwork.title} — image {self.display_order + 1}"


class ContactMessage(models.Model):
    class MessageType(models.TextChoices):
        GENERAL = "general", "General enquiry"
        ARTWORK = "artwork", "Artwork enquiry"

    message_type = models.CharField(
        max_length=12, choices=MessageType.choices, default=MessageType.GENERAL
    )
    name = models.CharField(max_length=160)
    email = models.EmailField()
    organisation = models.CharField(max_length=180, blank=True)
    message = models.TextField()
    artwork = models.ForeignKey(
        Artwork,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="enquiries",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)

    class Meta:
        ordering = ("-created_at",)
        verbose_name = "incoming message"
        verbose_name_plural = "incoming messages"

    def __str__(self):
        return f"{self.name} — {self.get_message_type_display()}"
