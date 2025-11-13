from django.contrib.auth.models import AnonymousUser

from rest_framework import status, viewsets
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from .models import Notification
from .serializers import (
    EmailNotificationSerializer,
    NotificationSerializer,
    RegisterSerializer,
    SMSNotificationSerializer,
    TelegramNotificationSerializer,
)
from .services import NotificationService


class NotificationViewSet(viewsets.ModelViewSet):
    queryset = Notification.objects.all()
    serializer_class = NotificationSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        user = self.request.user
        if isinstance(user, AnonymousUser):
            return Notification.objects.none()
        return Notification.objects.filter(user=user)


class BaseNotificationSendAPIView(APIView):
    permission_classes = [AllowAny]
    serializer_class = None
    fallback_channels = ["email", "telegram", "sms"]

    def _get_fallback_order(self):
        if self.channel not in self.fallback_channels:
            return [self.channel]
        idx = self.fallback_channels.index(self.channel)
        return self.fallback_channels[idx:] + self.fallback_channels[:idx]

    def _resolve_user(self, request):
        user = getattr(request, "user", None)
        if user and user.is_authenticated:
            return user
        return None

    def post(self, request):
        if not self.serializer_class or not self.channel:
            return Response(
                {"detail": "Channel is not configured."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        user = self._resolve_user(request)
        if not user:
            return Response(
                {"detail": "Authentication required"},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        title = serializer.get_title()
        message = serializer.get_message()
        recipient = serializer.get_recipient(data)

        service = NotificationService()
        success, error, used_channel = service.send_with_fallback(
            user=user,
            title=title,
            message=message,
            channels=self._get_fallback_order(),
            recipient=recipient,
        )

        if success:
            return Response({"status": "sent", "channel": used_channel or self.channel})

        status_code = (
            status.HTTP_400_BAD_REQUEST if error and "must first" in error.lower() else status.HTTP_500_INTERNAL_SERVER_ERROR
        )
        return Response(
            {"status": "failed", "channel": used_channel or self.channel, **({"error": error} if error else {})},
            status=status_code,
        )


class EmailNotificationAPIView(BaseNotificationSendAPIView):
    serializer_class = EmailNotificationSerializer
    channel = "email"


class SMSNotificationAPIView(BaseNotificationSendAPIView):
    serializer_class = SMSNotificationSerializer
    channel = "sms"


class TelegramNotificationAPIView(BaseNotificationSendAPIView):
    serializer_class = TelegramNotificationSerializer
    channel = "telegram"


class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        refresh = RefreshToken.for_user(user)
        return Response(
            {
                "status": "registered",
                "email": user.email,
                "access": str(refresh.access_token),
                "refresh": str(refresh),
            },
            status=status.HTTP_201_CREATED,
        )
