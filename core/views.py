import requests
from django.conf import settings
from django.contrib import messages
from django.shortcuts import redirect, render

from contact.models import ContactSubmission
from core.models import Leadership, Management, PartnerLogo


def _send_telegram(text: str) -> tuple[bool, str]:
    if not settings.TELEGRAM_BOT_TOKEN or not settings.TELEGRAM_CHAT_ID:
        return False, "Telegram credentials are not configured"

    url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage"
    try:
        response = requests.post(
            url,
            data={"chat_id": settings.TELEGRAM_CHAT_ID, "text": text},
            timeout=10,
        )
    except Exception as exc:
        return False, str(exc)

    if response.status_code == 200:
        return True, ""
    return False, f"Telegram returned HTTP {response.status_code}"


def _build_message(name, email, phone, message):
    return (
        "New inquiry\n\n"
        f"Name: {name}\n"
        f"Email: {email or '-'}\n"
        f"Phone: {phone or '-'}\n\n"
        f"Message:\n{message}"
    )


def _handle_submission(request, source, redirect_name):
    name = request.POST.get("name", "").strip()
    email = request.POST.get("email", "").strip()
    phone = request.POST.get("phone", "").strip()
    message = request.POST.get("message", "").strip()

    if not name or not message:
        messages.error(request, "Name and message are required.")
        return redirect(redirect_name)

    telegram_sent, telegram_error = _send_telegram(_build_message(name, email, phone, message))
    ContactSubmission.objects.create(
        source=source,
        name=name,
        email=email,
        phone=phone,
        message=message,
        telegram_sent=telegram_sent,
        telegram_error=telegram_error,
    )

    if telegram_sent:
        messages.success(request, "Your inquiry has been sent successfully.")
    else:
        messages.warning(
            request,
            "Your inquiry was saved. Telegram notification could not be delivered.",
        )

    return redirect(redirect_name)


def home(request):
    if request.method == "POST":
        return _handle_submission(request, ContactSubmission.Source.HOME, "home")

    partner_logos = PartnerLogo.objects.filter(is_active=True).order_by('order', 'name')
    return render(request, 'core/home.html', {'partner_logos': partner_logos})


def electric_power(request):
    return render(request, 'services/electric_power.html')


def security(request):
    return render(request, 'services/security.html')


def hot_water(request):
    return render(request, 'services/hot_water.html')


def steam_supply(request):
    return render(request, 'services/steam_supply.html')


def gas_supply(request):
    return render(request, 'services/gas_supply.html')


def dyeing_finishing(request):
    return render(request, 'projects/dyeing_finishing.html')


def flour_production(request):
    return render(request, 'projects/flour_production.html')


def power_generation(request):
    return render(request, 'projects/power_generation.html')


def garment_manufacturing(request):
    return render(request, 'projects/garment_manufacturing.html')


def oil_production(request):
    return render(request, 'projects/oil_production.html')


def location(request):
    return render(request, 'contact/location.html')


def feedback_view(request):
    if request.method == "POST":
        return _handle_submission(request, ContactSubmission.Source.FEEDBACK, "feedback")

    return render(request, "contact/feedback.html")


def management_list(request):
    managements = Management.objects.all().order_by('order')
    return render(request, 'contact/management.html', {'managements': managements})


def leadership_list(request):
    leaderships = Leadership.objects.all().order_by('order')
    return render(request, 'contact/leadership.html', {'leaderships': leaderships})
