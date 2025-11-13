import re

from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import Notification, UserProfile


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ["id", "title", "message", "status", "created_at"]


class RegisterSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=6)
    phone = serializers.CharField()
    telegram_user = serializers.CharField()

    def validate_email(self, value: str) -> str:
        User = get_user_model()
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("User with this email already exists.")
        return value

    def validate_phone(self, value: str) -> str:
        digits = re.sub(r"\D", "", value)
        if len(digits) < 10:
            raise serializers.ValidationError("Phone number must contain at least 10 digits.")
        return digits

    def validate_telegram_user(self, value: str) -> str:
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Telegram username or chat_id is required.")
        return value

    def create(self, validated_data):
        User = get_user_model()
        email = validated_data["email"]
        password = validated_data["password"]
        phone = validated_data["phone"]
        telegram_user = validated_data["telegram_user"]

        user = User.objects.create_user(username=email, email=email, password=password)
        profile: UserProfile | None = getattr(user, "profile", None)
        if profile:
            profile.phone = phone
            profile.telegram_chat_id = telegram_user
            profile.save(update_fields=["phone", "telegram_chat_id"])
        return user


class BaseSendSerializer(serializers.Serializer):
    default_title = "Уведомление"
    default_message = "Уведомление получено"

    def get_title(self) -> str:
        return self.default_title

    def get_message(self) -> str:
        return self.default_message

    def get_recipient(self, data: dict) -> str | None:
        raise NotImplementedError("Serializer must implement get_recipient()")


class EmailNotificationSerializer(BaseSendSerializer):
    email = serializers.EmailField(required=False, allow_blank=True)

    def get_recipient(self, data: dict) -> str | None:
        return data.get("email") or None


class SMSNotificationSerializer(BaseSendSerializer):
    number = serializers.CharField(required=False, allow_blank=True)

    def validate_number(self, value: str) -> str:
        digits = re.sub(r"\D", "", value)
        if value and len(digits) < 10:
            raise serializers.ValidationError("Phone number must contain at least 10 digits.")
        return digits if value else value

    def get_recipient(self, data: dict) -> str | None:
        return data.get("number") or None


class TelegramNotificationSerializer(BaseSendSerializer):
    telegram_user = serializers.CharField(
        required=False,
        allow_blank=True,
        help_text="Telegram chat_id (numeric) or username (with or without @). User must first start a conversation with @Loggertyqbot",
    )

    def get_recipient(self, data: dict) -> str | None:
        return data.get("telegram_user") or None

    def validate_telegram_user(self, value: str) -> str:
        return value.strip() if value else value
