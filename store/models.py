from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils import timezone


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


class PageDescription(models.Model):
    class Page(models.TextChoices):
        HOME = "home", "Главная"
        CATALOG = "catalog", "Каталог"
        ARTICLE_SEARCH = "article_search", "Поиск по артикулу"
        DELIVERY = "delivery", "Доставка и оплата"
        ABOUT = "about", "О компании"
        CONTACTS = "contacts", "Контакты"
        LOGIN = "login", "Вход"
        REGISTER = "register", "Регистрация"
        PROFILE = "profile", "Личный кабинет"
        FAVORITES = "favorites", "Избранное"
        RECENTLY_VIEWED = "recently_viewed", "Недавно просмотренные"
        ORDER_HISTORY = "order_history", "Мои заказы"
        CHECKOUT = "checkout", "Оформление заказа"

    page = models.CharField(max_length=24, choices=Page.choices, unique=True)
    description = models.TextField()

    class Meta:
        ordering = ["page"]
        verbose_name = "описание страницы"
        verbose_name_plural = "описания страниц"

    def __str__(self):
        return self.get_page_display()


class PageSection(models.Model):
    page_description = models.ForeignKey(
        PageDescription,
        on_delete=models.CASCADE,
        related_name="sections",
    )
    title = models.CharField(max_length=120)
    text = models.TextField()
    position = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["position", "pk"]

    def __str__(self):
        return f"{self.page_description.get_page_display()}: {self.title}"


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
    price_is_estimate = models.BooleanField(
        default=False,
        verbose_name="Предварительная цена",
        help_text="Отметьте, если цена временная и должна быть подтверждена.",
    )
    in_stock = models.BooleanField(default=True)
    quote_only = models.BooleanField(default=False)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.sku})"


class Favorite(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="favorite_products",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="favorited_by",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "product"],
                name="unique_user_favorite_product",
            )
        ]

    def __str__(self):
        return f"{self.user} — {self.product}"


class RecentlyViewed(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="recently_viewed_products",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="recently_viewed_by",
    )
    viewed_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-viewed_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "product"],
                name="unique_user_recently_viewed_product",
            )
        ]

    def __str__(self):
        return f"{self.user} — {self.product}"


class SavedEquipment(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="saved_equipment",
    )
    manufacturer = models.CharField(max_length=100)
    model_name = models.CharField(max_length=100)
    year = models.PositiveSmallIntegerField(null=True, blank=True)
    notes = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "saved equipment"
        verbose_name_plural = "saved equipment"

    def __str__(self):
        return f"{self.manufacturer} {self.model_name}"


class Order(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Ожидает подтверждения"
        CONFIRMED = "confirmed", "Подтверждён"
        COMPLETED = "completed", "Завершён"
        CANCELLED = "cancelled", "Отменён"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="store_orders",
        null=True,
        blank=True,
    )
    customer_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=30)
    city = models.CharField(max_length=120)
    address = models.CharField(max_length=255)
    comment = models.CharField(max_length=1000, blank=True)
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.PENDING,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Заказ №{self.pk} — {self.customer_name}"

    @property
    def total(self):
        return sum(
            (item.line_total for item in self.items.all()),
            start=Decimal("0.00"),
        )


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(
        Product,
        on_delete=models.SET_NULL,
        related_name="order_items",
        null=True,
        blank=True,
    )
    product_name = models.CharField(max_length=160)
    sku = models.CharField(max_length=50)
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        ordering = ["pk"]

    def __str__(self):
        return f"{self.sku} × {self.quantity}"

    @property
    def line_total(self):
        return self.unit_price * self.quantity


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
