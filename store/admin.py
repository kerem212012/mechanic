from django.contrib import admin

from .models import Category, PartsRequest, Product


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
        "in_stock",
        "quote_only",
    ]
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
