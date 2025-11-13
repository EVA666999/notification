from django.conf import settings
from django.core.mail import send_mail


def _resolve_from_email() -> str:
    from_email = getattr(settings, "DEFAULT_FROM_EMAIL", "") or getattr(settings, "EMAIL_HOST_USER", "")
    return getattr(settings, "EMAIL_HOST_USER", "") if from_email == "EMAIL_HOST_USER" else from_email


def send_email(user, title: str, message: str, recipient: str | None = None) -> tuple[bool, str]:
    target = recipient or getattr(user, "email", None)
    if not target:
        return False, "Recipient email is not set"

    from_email = _resolve_from_email()
    if not from_email:
        return False, "From email is not configured"

    try:
        result = send_mail(title or "Уведомление", message, from_email, [target])
        if result > 0:
            return True, ""
        return False, "Email backend did not accept the message"
    except Exception as exc:  # noqa: BLE001
        return False, str(exc)
