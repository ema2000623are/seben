"""Administration Django de l'espace cabinet."""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User

from .models import (
    AuditEntry,
    Cabinet,
    Client,
    CompliancePeriod,
    Document,
    ItemStatus,
    UserProfile,
)


@admin.register(Cabinet)
class CabinetAdmin(admin.ModelAdmin):
    list_display = ("name", "city", "phone", "email", "demo", "created_at")
    search_fields = ("name", "city", "email")
    list_filter = ("demo", "city")


class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    extra = 0
    fields = ("cabinet", "role", "phone")


class UserAdmin(BaseUserAdmin):
    inlines = [UserProfileInline]
    list_display = ("username", "get_full_name", "email", "is_active", "is_superuser")


admin.site.unregister(User)
admin.site.register(User, UserAdmin)


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "cabinet", "role", "phone")
    list_filter = ("role", "cabinet")
    search_fields = ("user__username", "user__first_name", "user__last_name")
    autocomplete_fields = ("user", "cabinet")


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ("name", "cabinet", "regime", "sector", "status", "employees", "phone")
    list_filter = ("status", "regime", "sector", "cabinet")
    search_fields = ("name", "short_name", "nif", "rccm", "contact_name", "phone")
    readonly_fields = ("access_token", "created_at", "updated_at")
    autocomplete_fields = ("cabinet",)
    fieldsets = (
        ("Identité", {"fields": ("cabinet", "name", "short_name", "legal_form", "regime", "sector", "status")}),
        ("Identifiants", {"fields": ("nif", "rccm")}),
        ("Contact", {"fields": ("contact_name", "phone", "email", "address")}),
        ("Exploitation", {"fields": ("employees", "started_on", "notes")}),
        ("Portail", {"fields": ("portal_enabled", "access_token")}),
        ("Traçabilité", {"fields": ("created_at", "updated_at")}),
    )


class ItemStatusInline(admin.TabularInline):
    model = ItemStatus
    extra = 0
    fields = ("item_code", "status", "updated_at", "updated_by")
    readonly_fields = ("updated_at",)


class DocumentInline(admin.TabularInline):
    model = Document
    extra = 0
    fields = ("item_code", "file", "original_name", "source", "uploaded_at")
    readonly_fields = ("uploaded_at",)


@admin.register(CompliancePeriod)
class CompliancePeriodAdmin(admin.ModelAdmin):
    list_display = ("client", "period", "last_reminder_at", "updated_at")
    list_filter = ("period", "client__cabinet")
    search_fields = ("client__name",)
    inlines = [ItemStatusInline, DocumentInline]
    autocomplete_fields = ("client",)
    readonly_fields = ("updated_at",)


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ("original_name", "period", "item_code", "source", "uploaded_at")
    list_filter = ("source", "period__period", "period__client__cabinet")
    search_fields = ("original_name", "period__client__name")
    readonly_fields = ("size", "content_type", "uploaded_at")


@admin.register(AuditEntry)
class AuditEntryAdmin(admin.ModelAdmin):
    list_display = ("created_at", "cabinet", "client", "action", "actor_name", "detail")
    list_filter = ("cabinet", "action", "created_at")
    search_fields = ("action", "detail", "actor_name", "client__name", "cabinet__name")
    readonly_fields = ("cabinet", "client", "actor", "actor_name", "action", "detail", "created_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
