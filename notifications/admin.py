from django.contrib import admin

from .models import Notification, NotificationAttempt, UserProfile


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "title", "status", "created_at")
    search_fields = ("title", "message", "user__username")
    list_filter = ("status", "created_at")


@admin.register(NotificationAttempt)
class NotificationAttemptAdmin(admin.ModelAdmin):
    list_display = ("id", "notification", "channel", "success", "created_at")
    list_filter = ("channel", "success", "created_at")
    search_fields = ("notification__title", "notification__user__username")


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "phone", "telegram_chat_id")
    search_fields = ("user__username", "user__email", "phone", "telegram_chat_id")
