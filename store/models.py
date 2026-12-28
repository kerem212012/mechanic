from django.db import models


class Category(models.Model):
    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=90, unique=True)
    description = models.CharField(max_length=180)
    icon = models.CharField(max_length=8, default="⚙")
    parent = models.ForeignKey(
        "self",
        on_delete=models.PROTECT,
        related_name="children",
        null=True,
        blank=True,
    )

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name


class Product(models.Model):
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="products")
    name = models.CharField(max_length=160)
    sku = models.CharField(max_length=50, unique=True)
    brand = models.CharField(max_length=60)
    oem_code = models.CharField(max_length=80, blank=True)
    alternate_codes = models.TextField(blank=True)
    weight_kg = models.DecimalField(
        max_digits=8, decimal_places=3, null=True, blank=True
    )
    fitment = models.TextField(blank=True)
    photo = models.CharField(max_length=160, blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    in_stock = models.BooleanField(default=True)
    quote_only = models.BooleanField(default=False)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.sku})"


class PartsRequest(models.Model):
    phone = models.CharField(max_length=30)
    details = models.TextField(max_length=1000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "parts request"
        verbose_name_plural = "parts requests"

    def __str__(self):
        return f"{self.phone} — {self.created_at:%d.%m.%Y %H:%M}"
