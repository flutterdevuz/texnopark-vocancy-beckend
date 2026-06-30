import json

from django import forms
from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from django.contrib.admin.helpers import ACTION_CHECKBOX_NAME
from django.template.response import TemplateResponse

from .firebase import send_notification
from .models import Notification, User, Vacancy, VacancyApplication, News


class AdminNotificationForm(forms.Form):
    title = forms.CharField(label="Title", max_length=255)
    body = forms.CharField(label="Body", widget=forms.Textarea)
    data = forms.CharField(
        label="Data JSON",
        required=False,
        initial="{}",
        widget=forms.Textarea(attrs={"rows": 4}),
        help_text='Masalan: {"type": "admin_message"}',
    )

    def clean_data(self):
        value = self.cleaned_data["data"] or "{}"
        try:
            data = json.loads(value)
        except json.JSONDecodeError as exc:
            raise forms.ValidationError(f"JSON noto'g'ri: {exc}") from exc

        if not isinstance(data, dict):
            raise forms.ValidationError("Data JSON object bo'lishi kerak.")

        return data


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    list_display = ("phone", "name", "surname", "role", "direction", "is_active")
    list_filter = ("role", "direction", "is_active", "is_staff")
    search_fields = ("phone", "name", "surname")
    ordering = ("phone",)
    actions = ("send_notification_to_selected",)
    fieldsets = (
        (None, {"fields": ("phone", "password")}),
        ("Shaxsiy ma'lumotlar", {"fields": ("name", "surname", "direction", "role")}),
        ("Ruxsatlar", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Muhim sanalar", {"fields": ("last_login", "created_at", "updated_at")}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("phone", "name", "surname", "direction", "role", "password1", "password2"),
            },
        ),
    )
    readonly_fields = ("created_at", "updated_at")

    @admin.action(description="Tanlangan userlarga notification yuborish")
    def send_notification_to_selected(self, request, queryset):
        if "apply" in request.POST:
            form = AdminNotificationForm(request.POST)
            if form.is_valid():
                title = form.cleaned_data["title"]
                body = form.cleaned_data["body"]
                data = form.cleaned_data["data"]
                sent_count = 0

                for user in queryset:
                    send_notification(user, title, body, data)
                    sent_count += 1

                self.message_user(
                    request,
                    f"{sent_count} ta userga notification yuborildi.",
                    messages.SUCCESS,
                )
                return None
        else:
            form = AdminNotificationForm()

        context = {
            **self.admin_site.each_context(request),
            "title": "Notification yuborish",
            "users": queryset,
            "form": form,
            "action_checkbox_name": ACTION_CHECKBOX_NAME,
            "action_name": "send_notification_to_selected",
        }
        return TemplateResponse(request, "admin/send_notification.html", context)


@admin.register(Vacancy)
class VacancyAdmin(admin.ModelAdmin):
    list_display = ("name", "teacher", "direction", "money", "deadline", "is_active", "created_at")
    list_filter = ("direction", "is_active")
    search_fields = ("name", "teacher__phone", "teacher__name", "teacher__surname")


@admin.register(VacancyApplication)
class VacancyApplicationAdmin(admin.ModelAdmin):
    list_display = ("vacancy", "user", "status", "created_at")
    list_filter = ("status",)
    search_fields = ("vacancy__name", "user__phone", "user__name", "user__surname")


@admin.register(News)
class NewsAdmin(admin.ModelAdmin):
    list_display = ("title", "teacher", "created_at")
    search_fields = ("title", "content", "teacher__name")


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("title", "user", "is_sent", "is_read", "created_at")
    list_filter = ("is_sent", "is_read")
    search_fields = ("title", "body", "user__phone")
    readonly_fields = ("created_at",)
