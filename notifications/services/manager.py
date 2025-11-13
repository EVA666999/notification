from collections.abc import Iterable

from django.conf import settings

from ..models import Notification, NotificationAttempt
from .email import send_email
from .sms import send_sms
from .telegram import send_telegram


class NotificationService:
    CHANNELS = {
        "email": send_email,
        "sms": send_sms,
        "telegram": send_telegram,
    }

    def _resolve_channels(self, channels: Iterable[str] | None) -> list[str]:
        if channels is None:
            return list(self.CHANNELS.keys())
        filtered = [c for c in channels if c in self.CHANNELS]
        return filtered or list(self.CHANNELS.keys())

    def _resolve_recipient(self, recipient, channel: str, user=None):
        """Разрешает recipient для канала. Если recipient не подходит, пытается взять из профиля/настроек."""
        if isinstance(recipient, dict):
            recipient = recipient.get(channel)

        if recipient:
            if channel == "email" and "@" in str(recipient):
                return recipient
            if channel == "sms" and any(c.isdigit() for c in str(recipient)):
                return recipient
            if channel == "telegram":
                return recipient

        if channel == "email":
            if user and getattr(user, "email", None):
                return user.email
        elif channel == "sms":
            phone = None
            if user:
                phone = getattr(getattr(user, "profile", None), "phone", None)
            if not phone:
                phone = getattr(settings, "NOTIFICATIONS_DEFAULT_PHONE", "")
            if phone:
                return phone
        elif channel == "telegram":
            chat_id = None
            if user:
                chat_id = getattr(getattr(user, "profile", None), "telegram_chat_id", None)
            if not chat_id:
                chat_id = getattr(settings, "TELEGRAM_CHAT_ID", "")
            if chat_id:
                return chat_id

        return recipient

    def send(
        self,
        user,
        title: str,
        message: str,
        channels: Iterable[str] | None = None,
        recipient=None,
    ):
        selected_channels = self._resolve_channels(channels)

        notification = Notification.objects.create(
            user=user,
            title=title,
            message=message,
        )

        last_error = None
        for channel in selected_channels:
            handler = self.CHANNELS[channel]
            channel_recipient = self._resolve_recipient(recipient, channel, user)
            success, error = handler(user, title, message, channel_recipient)

            NotificationAttempt.objects.create(
                notification=notification,
                channel=channel,
                success=success,
                error=error or "",
            )

            if success:
                notification.status = "sent"
                notification.save(update_fields=["status"])
                return True, None

            last_error = error

        notification.status = "failed"
        notification.save(update_fields=["status"])
        return False, last_error

    def send_with_fallback(
        self,
        user,
        title: str,
        message: str,
        channels: Iterable[str] | None = None,
        recipient=None,
    ) -> tuple[bool, str | None, str | None]:
        """Отправка с fallback логикой. Возвращает (success, error, used_channel)."""
        selected_channels = self._resolve_channels(channels)

        notification = Notification.objects.create(
            user=user,
            title=title,
            message=message,
        )

        last_error = None
        for channel in selected_channels:
            handler = self.CHANNELS[channel]
            channel_recipient = self._resolve_recipient(recipient, channel, user)
            success, error = handler(user, title, message, channel_recipient)

            NotificationAttempt.objects.create(
                notification=notification,
                channel=channel,
                success=success,
                error=error or "",
            )

            if success:
                notification.status = "sent"
                notification.save(update_fields=["status"])
                return True, None, channel

            last_error = error

        notification.status = "failed"
        notification.save(update_fields=["status"])
        return False, last_error, None
