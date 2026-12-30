from decimal import Decimal

from django.db import migrations, models


TEMPORARY_PRICES = {
    "5109989": Decimal("2500.00"),
    "5116247": Decimal("3500.00"),
}


def set_temporary_prices(apps, schema_editor):
    Product = apps.get_model("store", "Product")
    for oem_code, price in TEMPORARY_PRICES.items():
        Product.objects.filter(
            sku=oem_code,
            brand="CASE / New Holland",
        ).update(
            price=price,
            price_is_estimate=True,
            in_stock=True,
            quote_only=False,
        )


def restore_quote_only_status(apps, schema_editor):
    Product = apps.get_model("store", "Product")
    Product.objects.filter(
        sku__in=TEMPORARY_PRICES,
        brand="CASE / New Holland",
    ).update(
        price=Decimal("0.00"),
        price_is_estimate=False,
        in_stock=False,
        quote_only=True,
    )


class Migration(migrations.Migration):
    dependencies = [
        ("store", "0012_seed_page_descriptions"),
    ]

    operations = [
        migrations.AddField(
            model_name="product",
            name="price_is_estimate",
            field=models.BooleanField(
                default=False,
                help_text="Отметьте, если цена временная и должна быть подтверждена.",
                verbose_name="Предварительная цена",
            ),
        ),
        migrations.RunPython(set_temporary_prices, restore_quote_only_status),
    ]
