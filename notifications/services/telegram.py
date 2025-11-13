import requests
from django.conf import settings


def _resolve_chat_id_by_username(token: str, username: str) -> str | None:
    """Resolve Telegram chat_id by username using getUpdates API."""
    if not username or not token:
        return None
    
    # Remove @ if present
    username = username.lstrip("@").lower()
    
    try:
        # Get recent updates to find chat_id by username
        get_updates_url = f"https://api.telegram.org/bot{token}/getUpdates"
        response = requests.get(get_updates_url, params={"limit": 100}, timeout=5)
        
        if response.ok:
            data = response.json()
            if data.get("ok") and "result" in data:
                updates = data["result"]
                # Search through updates for matching username
                for update in updates:
                    message = update.get("message", {})
                    from_user = message.get("from", {})
                    chat = message.get("chat", {})
                    
                    # Check if username matches
                    if from_user.get("username", "").lower() == username:
                        chat_id = chat.get("id")
                        if chat_id:
                            return str(chat_id)
                    
                    # Also check chat username
                    if chat.get("username", "").lower() == username:
                        chat_id = chat.get("id")
                        if chat_id:
                            return str(chat_id)
    except Exception:  # noqa: BLE001
        pass
    
    return None


def send_telegram(user, title: str, message: str, recipient: str | None = None) -> tuple[bool, str]:
    token = getattr(settings, "TELEGRAM_BOT_TOKEN", "")
    raw_chat_id = (
        recipient
        or getattr(getattr(user, "profile", None), "telegram_chat_id", "")
        or getattr(settings, "TELEGRAM_CHAT_ID", "")
    )

    if not token or not raw_chat_id:
        return False, "Telegram credentials or chat id missing"

    # Normalize chat_id: remove @ if present, keep as-is if numeric
    chat_id = str(raw_chat_id).strip()
    if chat_id.startswith("@"):
        chat_id = chat_id[1:]

    # If username (not numeric), try to get chat_id via getUpdates API
    original_chat_id = chat_id
    if not chat_id.isdigit():
        resolved_chat_id = _resolve_chat_id_by_username(token, chat_id)
        if resolved_chat_id:
            chat_id = resolved_chat_id
        else:
            # Username not found in recent updates
            return False, (
                f"Telegram error: Could not find chat_id for username '{original_chat_id}'. "
                "User must have sent at least one message to @Loggertyqbot recently. "
                "Alternatively, use numeric chat_id instead of username."
            )

    payload = {
        "chat_id": chat_id,
        "text": f"{title}\n{message}" if title else message,
    }

    url = f"https://api.telegram.org/bot{token}/sendMessage"

    try:
        response = requests.post(url, data=payload, timeout=5)
        if response.ok:
            return True, ""

        # Parse Telegram API error response
        try:
            error_data = response.json()
            error_code = error_data.get("error_code")
            description = error_data.get("description", "")

            # Common errors when user hasn't started conversation
            if error_code == 403 or "bot was blocked" in description.lower():
                return False, (
                    "Telegram error: User must first start a conversation with @Loggertyqbot. "
                    "Please send /start command to the bot first."
                )
            if error_code == 400 and ("chat not found" in description.lower() or "chat_id" in description.lower()):
                return False, (
                    "Telegram error: Invalid chat_id/username or user hasn't started conversation with @Loggertyqbot. "
                    "Please ensure: 1) User has sent /start to @Loggertyqbot, 2) chat_id/username is correct. "
                    f"Original error: {description}"
                )

            return False, f"Telegram API error ({error_code}): {description}"
        except (ValueError, KeyError):
            return False, f"Telegram API error: {response.text}"

    except Exception as exc:  # noqa: BLE001
        return False, str(exc)

