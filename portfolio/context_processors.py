from .models import SiteProfile, Skill, Tool


def portfolio_context(request):
    return {
        "site_profile": SiteProfile.get_solo(),
        "visible_skills": Skill.objects.filter(is_active=True),
        "visible_tools": Tool.objects.filter(is_active=True),
    }
