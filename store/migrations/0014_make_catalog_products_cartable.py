from decimal import Decimal

from django.db import migrations


TEMPORARY_PRICE = Decimal("1000.00")


def make_catalog_cartable(apps, schema_editor):
    Product = apps.get_model("store", "Product")
    Product.objects.filter(price=Decimal("0.00")).update(
        price=TEMPORARY_PRICE,
        price_is_estimate=True,
    )
    Product.objects.all().update(in_stock=True, quote_only=False)


def restore_catalog_status(apps, schema_editor):
    Product = apps.get_model("store", "Product")
    Product.objects.filter(
        price=TEMPORARY_PRICE,
        price_is_estimate=True,
    ).update(
        price=Decimal("0.00"),
        price_is_estimate=False,
        in_stock=False,
        quote_only=True,
    )
    Product.objects.filter(sku="UC-230-42").update(in_stock=False)


class Migration(migrations.Migration):
    dependencies = [
        ("store", "0013_temporary_case_product_prices"),
    ]

    operations = [
        migrations.RunPython(make_catalog_cartable, restore_catalog_status),
    ]
