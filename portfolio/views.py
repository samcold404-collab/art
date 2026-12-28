import time
import smtplib

from django.core.mail import BadHeaderError, EmailMessage
from django.db import IntegrityError
from django.http import Http404, JsonResponse
from django.urls import reverse
from django.shortcuts import render
from django.views.decorators.http import require_GET, require_POST

from .forms import ArtworkInterestForm, HireForm
from .models import Artwork, ContactMessage, Education, Experience, Language, SiteProfile


def serialize_artwork(request, artwork):
    image = artwork.primary_image
    if not image:
        return None
    image_field = image.image_optimized if image.image_optimized else image.image
    return {
        "id": artwork.pk,
        "title": artwork.title,
        "image": image_field.url,
        "category": artwork.get_category_display(),
        "skills": ", ".join(skill.name for skill in artwork.skills_used.all()),
        "description": artwork.description,
        "price": (
            str(artwork.estimated_price_ksh)
            if artwork.estimated_price_ksh is not None
            else ""
        ),
        "size": artwork.size,
        "year": artwork.year or "",
        "status": artwork.get_status_display() if artwork.status else "",
        "interestUrl": request.build_absolute_uri(
            reverse("artwork_interest", args=[artwork.pk])
        ),
    }


def home(request):
    profile = SiteProfile.get_solo()
    featured = Artwork.objects.filter(is_visible=True, is_featured=True).prefetch_related(
        "images", "skills_used"
    )[:6]
    if not featured:
        featured = Artwork.objects.filter(is_visible=True).prefetch_related(
            "images", "skills_used"
        )[:6]
    artwork_details = [
        item
        for artwork in featured
        if (item := serialize_artwork(request, artwork)) is not None
    ]
    return render(
        request,
        "portfolio/home.html",
        {
            "profile": profile,
            "featured_artworks": featured,
            "artwork_details": artwork_details,
        },
    )


def about(request):
    profile = SiteProfile.get_solo()
    return render(
        request,
        "portfolio/about.html",
        {
            "profile": profile,
            "education": Education.objects.all(),
            "languages": Language.objects.all(),
        },
    )


def experience(request):
    return render(
        request,
        "portfolio/experience.html",
        {"experience": Experience.objects.all()},
    )


def gallery(request):
    published = Artwork.objects.filter(is_visible=True).prefetch_related(
        "images", "skills_used"
    )
    artworks = [
        item
        for artwork in published
        if (item := serialize_artwork(request, artwork)) is not None
    ]
    return render(
        request,
        "portfolio/gallery.html",
        {"artworks": artworks},
    )


@require_GET
def intro_data(request):
    artworks = Artwork.objects.filter(
        is_visible=True, show_in_intro=True
    ).prefetch_related("images")
    if not artworks:
        artworks = Artwork.objects.none()

    data = []
    for artwork in artworks:
        primary = artwork.primary_image
        if not primary:
            continue
        image_field = primary.image_optimized if primary.image_optimized else primary.image
        data.append(
            {
                "title": artwork.title,
                "image": image_field.url,
                "alt": primary.alt_text or artwork.title,
            }
        )
    profile = SiteProfile.get_solo()
    logo = (
        profile.logo_optimized.url
        if profile.logo_optimized
        else profile.logo.url if profile.logo else "/static/brand/logo.svg"
    )
    return JsonResponse(
        {
            "name": profile.name,
            "logo": request.build_absolute_uri(logo),
            "line_one": profile.intro_line_one,
            "line_two": profile.intro_line_two,
            "artworks": data,
        }
    )


@require_GET
def gallery_data(request):
    artworks = Artwork.objects.filter(is_visible=True).prefetch_related(
        "images", "skills_used"
    )
    data = []
    for artwork in artworks:
        primary = artwork.primary_image
        if not primary:
            continue
        image_field = (
            primary.image_optimized if primary.image_optimized else primary.image
        )
        data.append(
            {
                "id": artwork.pk,
                "title": artwork.title,
                "category": artwork.get_category_display(),
                "description": artwork.description,
                "skills": [skill.name for skill in artwork.skills_used.all()],
                "size": artwork.size,
                "year": artwork.year,
                "price": (
                    str(artwork.estimated_price_ksh)
                    if artwork.estimated_price_ksh is not None
                    else None
                ),
                "status": artwork.get_status_display() if artwork.status else "",
                "image": image_field.url,
                "alt": primary.alt_text or artwork.title,
            }
        )
    return JsonResponse({"artworks": data})


def artwork_interest(request, artwork_id):
    artwork = Artwork.objects.filter(pk=artwork_id, is_visible=True).first()
    if not artwork:
        raise Http404("Artwork not found.")

    if request.method == "GET":
        form = ArtworkInterestForm(initial={"form_started_at": int(time.time())})
        return render(
            request,
            "portfolio/artwork_interest.html",
            {"artwork": artwork, "form": form},
        )
    if request.method != "POST":
        return JsonResponse(
            {"ok": False, "error": "This request method is not supported."},
            status=405,
        )

    form = ArtworkInterestForm(request.POST)
    is_ajax = request.headers.get("x-requested-with") == "XMLHttpRequest"
    now = int(time.time())
    recent_submissions = request.session.get("artwork_interest_submissions", [])
    recent_submissions = [stamp for stamp in recent_submissions if now - stamp < 300]

    if len(recent_submissions) >= 3:
        error = "Please wait a few minutes before sending another enquiry."
        if is_ajax:
            return JsonResponse({"ok": False, "error": error}, status=429)
        form.add_error(None, error)
        return render(request, "portfolio/artwork_interest.html", {
            "artwork": artwork, "form": form
        }, status=429)
    if not form.is_valid():
        if is_ajax:
            return JsonResponse({"ok": False, "errors": form.errors.get_json_data()}, status=400)
        return render(request, "portfolio/artwork_interest.html", {
            "artwork": artwork, "form": form
        }, status=400)

    started_at = form.cleaned_data.get("form_started_at")
    if started_at:
        try:
            elapsed = now - int(started_at)
            if elapsed < 3:
                error = "Please review your message before sending."
                if is_ajax:
                    return JsonResponse({"ok": False, "error": error}, status=400)
                form.add_error(None, error)
                return render(request, "portfolio/artwork_interest.html", {
                    "artwork": artwork, "form": form
                }, status=400)
        except (TypeError, ValueError):
            error = "Please submit the form again."
            if is_ajax:
                return JsonResponse({"ok": False, "error": error}, status=400)
            form.add_error(None, error)
            return render(request, "portfolio/artwork_interest.html", {
                "artwork": artwork, "form": form
            }, status=400)

    message = form.save(commit=False)
    message.message_type = ContactMessage.MessageType.ARTWORK
    message.artwork = artwork
    try:
        message.save()
        recent_submissions.append(now)
        request.session["artwork_interest_submissions"] = recent_submissions

        profile = SiteProfile.get_solo()
        email_body = (
            f"Artwork: {artwork.title}\n"
            f"Name: {message.name}\n"
            f"Email: {message.email}\n"
            f"Organisation: {message.organisation or 'Not provided'}\n\n"
            f"{message.message}"
        )
        email = EmailMessage(
            subject=f"Artwork enquiry: {artwork.title}",
            body=email_body,
            from_email=None,
            to=[profile.email] if profile.email else [],
            reply_to=[message.email],
        )
        email.send(fail_silently=False)
        if is_ajax:
            return JsonResponse({"ok": True, "message": "Your interest has been sent."})
        return render(
            request,
            "portfolio/artwork_interest.html",
            {"artwork": artwork, "form": ArtworkInterestForm(), "sent": True},
        )
    except (IntegrityError, BadHeaderError, OSError, smtplib.SMTPException):
        message = "Your interest was saved, but email delivery could not be completed."
        if is_ajax:
            return JsonResponse({"ok": True, "message": message})
        return render(
            request,
            "portfolio/artwork_interest.html",
            {"artwork": artwork, "form": ArtworkInterestForm(), "sent": True},
        )


def hire_me(request):
    profile = SiteProfile.get_solo()
    form = HireForm()
    mail_status = None

    if request.method == "POST":
        form = HireForm(request.POST)
        now = int(time.time())
        recent_submissions = request.session.get("hire_submissions", [])
        recent_submissions = [stamp for stamp in recent_submissions if now - stamp < 300]

        if len(recent_submissions) >= 3:
            form.add_error(None, "Please wait a few minutes before sending another message.")
        elif form.is_valid():
            started_at = form.cleaned_data.get("form_started_at")
            if started_at:
                try:
                    elapsed = now - int(started_at)
                    if elapsed < 3:
                        form.add_error(None, "Please review your message before sending.")
                        return render(
                            request,
                            "portfolio/hire.html",
                            {"profile": profile, "form": form, "mail_status": mail_status},
                        )
                except (TypeError, ValueError):
                    form.add_error(None, "Please submit the form again.")

            if not form.errors:
                message = form.save(commit=False)
                message.message_type = message.MessageType.GENERAL
                try:
                    message.save()
                    recent_submissions.append(now)
                    request.session["hire_submissions"] = recent_submissions

                    email_body = (
                        f"Name: {message.name}\n"
                        f"Email: {message.email}\n"
                        f"Organisation: {message.organisation or 'Not provided'}\n\n"
                        f"{message.message}"
                    )
                    email = EmailMessage(
                        subject=f"Portfolio enquiry from {message.name}",
                        body=email_body,
                        from_email=None,
                        to=[profile.email] if profile.email else [],
                        reply_to=[message.email],
                    )
                    email.send(fail_silently=False)
                    mail_status = "saved_and_sent"
                except (IntegrityError, BadHeaderError, OSError, smtplib.SMTPException):
                    mail_status = "saved_email_failed"

                if mail_status == "saved_and_sent":
                    form = HireForm()

    form_started_at = int(time.time())
    if request.method != "POST" or form.errors:
        form.initial["form_started_at"] = form_started_at
    return render(
        request,
        "portfolio/hire.html",
        {"profile": profile, "form": form, "mail_status": mail_status},
    )
