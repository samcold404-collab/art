from django.contrib import admin
from django.templatetags.static import static
from django.utils.html import format_html

from .models import (
    Artwork,
    ArtworkImage,
    ContactMessage,
    Education,
    Experience,
    Language,
    SiteProfile,
    Skill,
    Tool,
)


class ArtworkImageInline(admin.TabularInline):
    model = ArtworkImage
    extra = 0
    fields = ("image", "image_preview", "alt_text", "display_order")
    readonly_fields = ("image_preview",)

    @admin.display(description="Preview")
    def image_preview(self, obj):
        if obj and obj.image_optimized:
            return format_html(
                '<img src="{}" alt="" style="max-height:90px;max-width:120px;">',
                obj.image_optimized.url,
            )
        if obj and obj.image:
            return format_html(
                '<img src="{}" alt="" style="max-height:90px;max-width:120px;">',
                obj.image.url,
            )
        return "Upload an image to see a preview."


@admin.register(SiteProfile)
class SiteProfileAdmin(admin.ModelAdmin):
    fieldsets = (
        ("Profile", {"fields": ("name", "location", "profile_text", "career_objective", "referees")}),
        ("Contact details and visibility", {
            "fields": (
                "email",
                "show_email",
                "phone",
                "show_phone",
                "whatsapp_number",
                "show_whatsapp",
                "show_location",
            )
        }),
        ("Images and introduction", {
            "fields": (
                "photo",
                "photo_preview",
                "logo",
                "logo_preview",
                "intro_line_one",
                "intro_line_two",
            ),
            "description": "The supplied SVG logo is used unless a PNG or WebP replacement is uploaded.",
        }),
        ("Record details", {"fields": ("updated_at",)}),
    )
    readonly_fields = ("photo_preview", "logo_preview", "updated_at")

    def has_add_permission(self, request):
        return not SiteProfile.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False

    @admin.display(description="Profile photo preview")
    def photo_preview(self, obj):
        if obj and obj.photo_optimized:
            return format_html(
                '<img src="{}" alt="" style="max-height:160px;max-width:160px;object-fit:cover;">',
                obj.photo_optimized.url,
            )
        return "No profile photo uploaded."

    @admin.display(description="Logo preview")
    def logo_preview(self, obj):
        if obj and obj.logo_optimized:
            logo_url = obj.logo_optimized.url
        elif obj and obj.logo:
            logo_url = obj.logo.url
        else:
            logo_url = static("brand/logo.svg")
        return format_html(
            '<img src="{}" alt="" style="height:64px;width:64px;">', logo_url
        )


@admin.register(Artwork)
class ArtworkAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "category",
        "status",
        "is_visible",
        "is_featured",
        "show_in_intro",
        "display_order",
    )
    list_filter = ("category", "status", "is_visible", "is_featured", "show_in_intro")
    search_fields = ("title", "description")
    filter_horizontal = ("skills_used",)
    inlines = (ArtworkImageInline,)
    fieldsets = (
        ("Artwork", {"fields": ("title", "category", "description", "skills_used")}),
        ("Details and sale status", {
            "fields": ("size", "year", "estimated_price_ksh", "status"),
            "description": "Leave unknown dimensions, year, or price blank. Prices are in Kenyan shillings.",
        }),
        ("Display", {"fields": ("is_visible", "is_featured", "show_in_intro", "display_order")}),
    )


@admin.register(Experience)
class ExperienceAdmin(admin.ModelAdmin):
    list_display = ("role", "organization", "start_date", "end_date", "is_current", "display_order")
    search_fields = ("role", "organization", "description")
    list_editable = ("display_order",)
    fieldsets = (
        ("Role", {"fields": ("role", "organization", "description")}),
        ("Dates", {
            "fields": ("start_date", "end_date", "is_current"),
            "description": "Leave dates empty when they are unknown.",
        }),
        ("Display order", {"fields": ("display_order",)}),
    )


@admin.register(Education)
class EducationAdmin(admin.ModelAdmin):
    list_display = ("title", "institution", "completion_date", "display_order")
    search_fields = ("title", "institution")
    list_editable = ("display_order",)


@admin.register(Language)
class LanguageAdmin(admin.ModelAdmin):
    list_display = ("name", "proficiency", "display_order")
    list_editable = ("display_order",)


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ("name", "logo_preview", "is_active", "display_order")
    list_filter = ("is_active",)
    search_fields = ("name",)
    list_editable = ("is_active", "display_order")
    readonly_fields = ("logo_preview",)
    fields = ("name", "description", "logo", "logo_preview", "is_active", "display_order")

    @admin.display(description="Logo preview")
    def logo_preview(self, obj):
        if obj and obj.logo_optimized:
            return format_html(
                '<img src="{}" alt="" style="max-height:50px;max-width:70px;">',
                obj.logo_optimized.url,
            )
        return "Name only (no logo uploaded)."


@admin.register(Tool)
class ToolAdmin(SkillAdmin):
    list_display = ("name", "logo_preview", "is_active", "display_order")


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "message_type", "artwork", "created_at", "is_read")
    list_filter = ("message_type", "is_read", "created_at")
    search_fields = ("name", "email", "organisation", "message")
    readonly_fields = ("created_at",)
    list_editable = ("is_read",)
    fields = (
        "message_type",
        "name",
        "email",
        "organisation",
        "message",
        "artwork",
        "created_at",
        "is_read",
    )
    date_hierarchy = "created_at"


admin.site.site_header = "Manahil Mohamed — Portfolio Admin"
admin.site.site_title = "Portfolio Admin"
admin.site.index_title = "Manage portfolio content"
