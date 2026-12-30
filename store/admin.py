from django.contrib import admin

from .models import (
    Category,
    Order,
    OrderItem,
    PageDescription,
    PageSection,
    PartsRequest,
    Product,
)


@admin.register(PageDescription)
class PageDescriptionAdmin(admin.ModelAdmin):
    list_display = ["page", "description_preview"]
    list_display_links = ["page"]
    search_fields = ["description"]
    fields = ["page", "description"]

    @admin.display(description="Описание")
    def description_preview(self, obj):
        return obj.description[:120]

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(PageSection)
class PageSectionAdmin(admin.ModelAdmin):
    list_display = ["page_description", "position", "title"]
    list_filter = ["page_description__page"]
    fields = ["page_description", "position", "title", "text"]

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "parent", "slug"]
    prepopulated_fields = {"slug": ["name"]}


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = [
        "name",
        "sku",
        "oem_code",
        "category",
        "brand",
        "price",
        "price_is_estimate",
        "in_stock",
        "quote_only",
    ]
    list_editable = ["price", "price_is_estimate"]
    list_filter = ["category", "brand", "in_stock", "quote_only"]
    search_fields = [
        "name",
        "sku",
        "oem_code",
        "alternate_codes",
        "brand",
        "fitment",
    ]


@admin.register(PartsRequest)
class PartsRequestAdmin(admin.ModelAdmin):
    list_display = ["phone", "created_at"]
    search_fields = ["phone", "details"]
    readonly_fields = ["created_at"]


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ["product", "product_name", "sku", "quantity", "unit_price"]


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = [
        "id",
        "customer_name",
        "phone",
        "city",
        "status",
        "created_at",
    ]
    list_filter = ["status", "created_at"]
    search_fields = ["customer_name", "phone", "city", "address"]
    readonly_fields = ["user", "created_at", "updated_at"]
    inlines = [OrderItemInline]
