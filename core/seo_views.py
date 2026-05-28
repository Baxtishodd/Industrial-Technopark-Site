from django.conf import settings
from django.http import HttpResponse
from django.urls import reverse


def robots_txt(request):
    lines = [
        "User-agent: *",
        "Allow: /",
        "Disallow: /set-language/",
    ]

    for code, _ in settings.LANGUAGES:
        lines.append(f"Disallow: /{code}/admin/")
        lines.append(f"Disallow: /{code}/panel/")

    lines.append(f"Sitemap: {request.build_absolute_uri(reverse('sitemap'))}")

    return HttpResponse("\n".join(lines), content_type="text/plain")
