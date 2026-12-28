import json
from decimal import Decimal
from pathlib import Path

from django.db import migrations


CATALOG_CATEGORIES = [
    (
        "Тракторы",
        "tractors",
        "Совместимые детали для тракторов Case IH и New Holland",
        "🚜",
    ),
    (
        "Комбайны",
        "combines",
        "Совместимые детали для комбайнов Case IH и New Holland",
        "🌾",
    ),
    (
        "Жатки и платформы",
        "headers-platforms",
        "Платформы, зерновые и кукурузные жатки",
        "⌁",
    ),
    (
        "Пресс-подборщики",
        "balers",
        "Совместимые детали для пресс-подборщиков",
        "▤",
    ),
    (
        "Уборка сахарного тростника",
        "sugar-cane-harvesters",
        "Детали уборочной техники для сахарного тростника",
        "⚙",
    ),
    (
        "Прочая сельхозтехника",
        "other-farm-equipment",
        "Косилки, валкообразователи и другая сельхозтехника",
        "◉",
    ),
]


def load_catalog():
    catalog_path = Path(__file__).resolve().parent.parent / "case_catalog.json"
    with catalog_path.open(encoding="utf-8") as catalog_file:
        return json.load(catalog_file)


def import_case_catalog(apps, schema_editor):
    Category = apps.get_model("store", "Category")
    Product = apps.get_model("store", "Product")

    categories = {}
    for name, slug, description, icon in CATALOG_CATEGORIES:
        category, _ = Category.objects.get_or_create(
            slug=slug,
            defaults={
                "name": name,
                "description": description,
                "icon": icon,
            },
        )
        categories[slug] = category

    records = load_catalog()
    Product.objects.bulk_create(
        [
            Product(
                category=categories[record["category_slug"]],
                name="Деталь CASE / New Holland",
                sku=record["sku"],
                brand="CASE / New Holland",
                oem_code=record["oem_code"],
                alternate_codes=", ".join(record["alternate_codes"]),
                weight_kg=(
                    Decimal(record["weight_kg"])
                    if record["weight_kg"] is not None
                    else None
                ),
                fitment=record["fitment"],
                price=Decimal("0.00"),
                in_stock=False,
                quote_only=True,
            )
            for record in records
        ],
        batch_size=100,
    )


def remove_case_catalog(apps, schema_editor):
    Product = apps.get_model("store", "Product")
    skus = [record["sku"] for record in load_catalog()]
    Product.objects.filter(sku__in=skus, brand="CASE / New Holland").delete()


class Migration(migrations.Migration):
    dependencies = [
        ("store", "0005_case_catalog_fields"),
    ]

    operations = [
        migrations.RunPython(import_case_catalog, remove_case_catalog),
    ]
