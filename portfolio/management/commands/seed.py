from django.conf import settings
from django.core.files import File
from django.core.management.base import BaseCommand

from portfolio.models import (
    Artwork,
    ArtworkImage,
    Education,
    Experience,
    Language,
    SiteProfile,
    Skill,
    Tool,
)


PROFILE = {
    "name": "Manahil Mohamed",
    "location": "Kakuma, Kenya",
    "email": "mohamedmanahil80@gmail.com",
    "phone": "+254 112 883 580",
    "whatsapp_number": "+254 112 883 580",
    "profile_text": (
        "A creative and versatile Visual Artist, Art Facilitator and Social-Emotional "
        "Learning (SEL) Trainer with experience in youth development, creative education "
        "and inclusive learning. Passionate about using art, storytelling and participatory "
        "approaches to promote self-expression, build confidence and support personal "
        "growth. Skilled in graphic design, mural painting, photography, videography, "
        "transcription, data annotation, sales and lead generation, and digital content creation."
    ),
    "career_objective": (
        "To contribute my artistic, digital, facilitation and social-emotional learning "
        "skills to an organisation committed to creativity, youth empowerment, education "
        "and community development, combining art, digital technology and innovative "
        "learning approaches to empower communities and create meaningful positive social change."
    ),
    "referees": "Available on request",
}

EXPERIENCE = [
    (
        "sel-facilitator",
        "SEL Facilitator",
        "Voice for Equity",
        "Facilitated SEL activities that encouraged self-awareness, emotional expression, "
        "confidence, positive relationships and personal development among young people.",
    ),
    (
        "visual-art-trainer",
        "Visual Art Trainer",
        "Voice for Equity",
        "Facilitated visual arts and creative workshops in artistic expression, graphic "
        "design, mural painting and visual storytelling.",
    ),
    (
        "inclusive-education-volunteer",
        "Inclusive Education Volunteer",
        "WeCanLead",
        "Supports inclusive learning and equal educational opportunities, encouraging "
        "participation of learners with diverse needs.",
    ),
    (
        "basic-computer-trainer",
        "Basic Computer Trainer",
        "",
        "Supported learners in basic computer skills and digital literacy.",
    ),
    (
        "volunteer-teacher",
        "Volunteer Teacher",
        "Alnur Primary",
        "Supported classroom teaching and pupil participation.",
    ),
    (
        "transcription-data-annotation",
        "Transcription and Data Annotation",
        "",
        "Converts recorded speech into text and reviews and labels information.",
    ),
    (
        "sales-lead-generation",
        "Sales and Lead Generation",
        "",
        "Identifies potential customers and contributes to outreach.",
    ),
    (
        "creative-visual-media",
        "Graphic Design, Mural Painting, Photography and Videography",
        "",
        "Creates visual and multimedia content for communication and storytelling.",
    ),
    ("art-gallery", "Art Gallery", "", ""),
]

EDUCATION = (
    "KCSE",
    "Advanced Computer Skills certificate",
    "Somali Bantu Digital Inclusion Program",
    "Humanity Hands",
    "Entrepreneurship (Inkomoko)",
    "Visual Arts certificate",
)

LANGUAGES = (
    ("Arabic", "Native"),
    ("English", ""),
    ("Kiswahili", ""),
)

SKILLS = (
    "Drawing and Painting",
    "Art Facilitation and Workshops",
    "Social-Emotional Learning",
    "Youth Mentorship",
    "Graphic Design",
    "Mural Painting",
    "Photography",
    "Videography",
    "Visual Storytelling",
    "Inclusive Learning",
    "Transcription",
    "Data Annotation",
    "Sales and Lead Generation",
    "Computer Skills",
    "Communication and Collaboration",
    "Painting",
    "Portraiture",
    "Composition",
    "Figure Painting",
    "Texture",
    "Pencil Shading",
    "Awareness Messaging",
)

ARTWORKS = (
    ("chains-and-voices", "chains-and-voices.jpg", "Chains and Voices", "painting",
     ("Painting", "Visual Storytelling"), ""),
    ("elder", "elder.jpg", "The Elder", "painting",
     ("Portraiture", "Painting"), ""),
    ("the-walk", "the-walk.jpg", "The Walk", "painting",
     ("Composition", "Painting"), ""),
    ("breaking-through", "breaking-through.jpg", "Breaking Through", "painting",
     ("Figure Painting", "Visual Storytelling"), ""),
    ("two-sides", "two-sides.jpg", "Two Sides", "painting",
     ("Portraiture", "Texture"), ""),
    ("portrait-in-pencil", "portrait-in-pencil.jpg", "Portrait in Pencil", "drawing",
     ("Pencil Shading", "Portraiture"), ""),
    ("climate-mural", "climate-mural.jpg", "Plant a Tree", "mural",
     ("Mural Painting", "Awareness Messaging"), Artwork.SaleStatus.NOT_FOR_SALE),
)


class Command(BaseCommand):
    help = "Load the supplied portfolio content without overwriting existing admin edits."

    def handle(self, *args, **options):
        created_profile = SiteProfile.objects.filter(pk=1).exists() is False
        profile, _ = SiteProfile.objects.get_or_create(pk=1, defaults=PROFILE)

        photo_path = settings.BASE_DIR / "artwork" / "profile-photo.jpg"
        if not profile.photo and photo_path.is_file():
            with photo_path.open("rb") as photo_file:
                profile.photo.save(photo_path.name, File(photo_file), save=True)

        for key, role, organization, description in EXPERIENCE:
            Experience.objects.get_or_create(
                seed_key=key,
                defaults={
                    "role": role,
                    "organization": organization,
                    "description": description,
                    "display_order": len(Experience.objects.all()),
                },
            )

        for order, title in enumerate(EDUCATION):
            Education.objects.get_or_create(
                title=title, defaults={"display_order": order}
            )

        for order, (name, proficiency) in enumerate(LANGUAGES):
            Language.objects.get_or_create(
                name=name,
                defaults={"proficiency": proficiency, "display_order": order},
            )

        for order, name in enumerate(SKILLS):
            Skill.objects.get_or_create(name=name, defaults={"display_order": order})

        Tool.objects.get_or_create(name="Canva", defaults={"display_order": 0})
        Tool.objects.get_or_create(name="Figma", defaults={"display_order": 1})

        artwork_directory = settings.BASE_DIR / "artwork"
        for order, (key, filename, title, category, skill_names, status) in enumerate(ARTWORKS):
            artwork, created = Artwork.objects.get_or_create(
                seed_key=key,
                defaults={
                    "title": title,
                    "category": category,
                    "status": status,
                    "display_order": order,
                        "is_featured": order < 3,
                        "show_in_intro": order < 5,
                },
            )
            if created:
                artwork.skills_used.set(Skill.objects.filter(name__in=skill_names))

            if not artwork.images.exists():
                image_path = artwork_directory / filename
                if image_path.is_file():
                    with image_path.open("rb") as image_file:
                        ArtworkImage.objects.create(
                            artwork=artwork,
                            image=File(image_file, name=filename),
                            alt_text=title,
                            display_order=0,
                        )
                else:
                    self.stderr.write(
                        self.style.WARNING(f"Artwork image not found; skipped: {image_path}")
                    )

        self.stdout.write(
            self.style.SUCCESS(
                f"Seed complete: profile {'created' if created_profile else 'kept'}, "
                f"{Experience.objects.count()} experience entries, "
                f"{Education.objects.count()} education entries, "
                f"{Language.objects.count()} languages, {Skill.objects.count()} skills, "
                f"{Tool.objects.count()} tools, and {Artwork.objects.count()} artworks."
            )
        )
