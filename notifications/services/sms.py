import re

import requests
from django.conf import settings


def _normalize_phone(phone: str | None) -> str:
    if not phone:
        return ""
    digits = re.sub(r"\D", "", phone)
    if not digits:
        return ""
    if digits.startswith("8") and len(digits) == 11:
        digits = "7" + digits[1:]
    elif len(digits) == 10 and digits.startswith("9"):
        digits = "7" + digits
    return digits


def send_sms(user, title: str, message: str, recipient: str | None = None) -> tuple[bool, str]:
    raw_phone = recipient or getattr(getattr(user, "profile", None), "phone", None)
    phone = _normalize_phone(raw_phone)

    if not phone:
        return False, "Recipient phone number missing"

    login = getattr(settings, "SMSC_LOGIN", "")
    password = getattr(settings, "SMSC_PASSWORD", "")
    sender = getattr(settings, "SMSC_SENDER", "")

    if not login or not password:
        return False, "SMSC credentials missing"

    params = {
        "login": login,
        "psw": password,
        "phones": phone,
        "mes": f"{title}: {message}",
        "charset": "utf-8",
        "fmt": 3,  # JSON response
    }

    normalized_sender = _normalize_phone(sender) if sender else sender
    if normalized_sender:
        params["sender"] = normalized_sender

    try:
        response = requests.get(
            "https://smsc.ru/sys/send.php", params=params, timeout=5
        )
    except Exception as exc:  # noqa: BLE001
        return False, str(exc)

    try:
        data = response.json()
    except ValueError as exc:
        return False, f"SMSC invalid JSON: {exc}"

    if response.status_code != 200:
        return False, f"SMSC HTTP error: {response.status_code}"

    if "error" in data:
        return False, f"SMSC error {data.get('error_code')}: {data.get('error')}"

    if data.get("cnt"):
        return True, ""

    return False, "SMSC unknown response"

