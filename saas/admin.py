"""Administration Django de la plateforme SaaS."""

from django.contrib import admin

from .models import Payment, Plan, PlatformSettings, Subscription


@admin.register(Plan)
class PlanAdmin(admin.ModelAdmin):
    list_display = ("name", "price_fcfa", "max_clients", "max_users", "is_active", "sort_order")
    list_editable = ("is_active", "sort_order")
    search_fields = ("name", "description")
    prepopulated_fields = {"code": ("name",)}


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ("cabinet", "plan", "status", "starts_on", "ends_on")
    list_filter = ("status", "plan")
    search_fields = ("cabinet__name",)
    autocomplete_fields = ("cabinet", "plan")
    date_hierarchy = "ends_on"


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("paid_on", "cabinet", "amount_fcfa", "method", "reference", "recorded_by")
    list_filter = ("method", "paid_on")
    search_fields = ("cabinet__name", "reference", "note")
    autocomplete_fields = ("cabinet", "subscription")
    date_hierarchy = "paid_on"
    readonly_fields = ("created_at",)


@admin.register(PlatformSettings)
class PlatformSettingsAdmin(admin.ModelAdmin):
    list_display = ("product_name", "support_email", "support_phone", "trial_days")

    def has_add_permission(self, request):
        return not PlatformSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False
