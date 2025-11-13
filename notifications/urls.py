from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .views import (
    EmailNotificationAPIView,
    NotificationViewSet,
    RegisterView,
    SMSNotificationAPIView,
    TelegramNotificationAPIView,
)

router = DefaultRouter()
router.register("notifications", NotificationViewSet)

urlpatterns = [
    path("", include(router.urls)),
    path("register/", RegisterView.as_view(), name="notifications-register"),
    path("token/", TokenObtainPairView.as_view(), name="notifications-token"),
    path("token/refresh/", TokenRefreshView.as_view(), name="notifications-token-refresh"),
    path("send/email/", EmailNotificationAPIView.as_view(), name="notifications-send-email"),
    path("send/sms/", SMSNotificationAPIView.as_view(), name="notifications-send-sms"),
    path("send/telegram/", TelegramNotificationAPIView.as_view(), name="notifications-send-telegram"),
]
