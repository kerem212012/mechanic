import json
from pathlib import Path

from django.db import migrations


def load_catalog():
    catalog_path = Path(__file__).resolve().parent.parent / "hydro_catalog.json"
    with catalog_path.open(encoding="utf-8") as catalog_file:
        return json.load(catalog_file)


def import_hydro_catalog(apps, schema_editor):
    Category = apps.get_model("store", "Category")
    Product = apps.get_model("store", "Product")
    records = load_catalog()
    categories = {
        slug: Category.objects.get(slug=slug)
        for slug in {record["category_slug"] for record in records}
    }

    Product.objects.bulk_create(
        [
            Product(
                category=categories[record["category_slug"]],
                name=record["name"],
                sku=record["sku"],
                brand="Multi-brand",
                oem_code=record["oem_code"],
                alternate_codes=", ".join(record["alternate_codes"]),
                fitment=record["fitment"],
                price="0.00",
                in_stock=False,
                quote_only=True,
            )
            for record in records
        ],
        batch_size=100,
    )


def remove_hydro_catalog(apps, schema_editor):
    Product = apps.get_model("store", "Product")
    skus = [record["sku"] for record in load_catalog()]
    Product.objects.filter(sku__in=skus, brand="Multi-brand").delete()


class Migration(migrations.Migration):
    dependencies = [
        ("store", "0008_attach_case_product_photos"),
    ]

    operations = [
        migrations.RunPython(import_hydro_catalog, remove_hydro_catalog),
    ]
