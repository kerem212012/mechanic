import json
from pathlib import Path

from django.db import migrations


def load_catalog():
    catalog_path = Path(__file__).resolve().parent.parent / "case_catalog.json"
    with catalog_path.open(encoding="utf-8") as catalog_file:
        return json.load(catalog_file)


def attach_case_photos(apps, schema_editor):
    Product = apps.get_model("store", "Product")
    records = load_catalog()
    photos_by_sku = {record["sku"]: record["photo"] for record in records}
    products = Product.objects.filter(
        brand="CASE / New Holland",
        sku__in=photos_by_sku,
    ).in_bulk(field_name="sku")
    missing_skus = set(photos_by_sku) - products.keys()
    if missing_skus:
        raise RuntimeError(
            f"CASE catalog products missing before photo import: {sorted(missing_skus)}"
        )

    for sku, product in products.items():
        product.photo = photos_by_sku[sku]
    Product.objects.bulk_update(products.values(), ["photo"], batch_size=100)


def clear_case_photos(apps, schema_editor):
    Product = apps.get_model("store", "Product")
    Product.objects.filter(brand="CASE / New Holland").update(photo="")


class Migration(migrations.Migration):
    dependencies = [
        ("store", "0007_case_product_photos"),
    ]

    operations = [
        migrations.RunPython(attach_case_photos, clear_case_photos),
    ]
