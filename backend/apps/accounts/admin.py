from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from apps.audit.admin_log import AuditedAdminMixin
from apps.audit.models import AuditEntry

from .models import AccountRequest, PhoneVerification, User


@admin.register(User)
class UserAdmin(AuditedAdminMixin, BaseUserAdmin):
    audit_category = AuditEntry.Category.USERS
    ordering = ["email"]
    list_display = ["email", "phone", "full_name", "role", "is_active", "locked_until"]
    list_filter = ["role", "is_active", "is_staff"]
    search_fields = ["email", "phone", "full_name"]
    readonly_fields = ["last_login", "date_joined", "consented_at"]
    fieldsets = (
        (None, {"fields": ("email", "phone", "password")}),
        ("Person", {"fields": ("full_name", "role", "village")}),
        ("Consent", {"fields": ("consent_version", "consented_at")}),
        ("Sign-in protection", {"fields": ("failed_sign_in_count", "locked_until")}),
        ("Preferences", {"fields": ("theme", "email_notifications")}),
        (
            "Django admin permissions",
            {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")},
        ),
        ("Dates", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("email", "full_name", "role", "password1", "password2"),
            },
        ),
    )


@admin.register(AccountRequest)
class AccountRequestAdmin(AuditedAdminMixin, admin.ModelAdmin):
    audit_category = AuditEntry.Category.USERS
    list_display = ["full_name", "email", "organisation", "status", "created_at"]
    list_filter = ["status"]
    search_fields = ["full_name", "email", "organisation"]
    readonly_fields = ["created_at"]


@admin.register(PhoneVerification)
class PhoneVerificationAdmin(admin.ModelAdmin):
    list_display = ["phone", "created_at", "expires_at", "attempts", "used_at"]
    readonly_fields = [f.name for f in PhoneVerification._meta.fields]
