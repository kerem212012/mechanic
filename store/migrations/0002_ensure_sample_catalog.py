from decimal import Decimal

from django.db import migrations


def ensure_sample_catalog(apps, schema_editor):
    Category = apps.get_model("store", "Category")
    Product = apps.get_model("store", "Product")

    if Category.objects.exists():
        return

    category_data = [
        ("Гидравлика", "hydraulics", "Насосы, клапаны и гидромоторы", "◉"),
        ("Ходовая часть", "undercarriage", "Гусеницы, ролики и звёздочки", "⌁"),
        ("Редукторы", "final-drives", "Бортовые и поворотные редукторы", "⚙"),
        ("Двигатель", "engine", "Детали и расходные материалы", "▤"),
        ("Фильтры", "filters", "Фильтры для планового ТО", "⬡"),
    ]
    categories = {
        slug: Category.objects.create(
            name=name, slug=slug, description=description, icon=icon
        )
        for name, slug, description, icon in category_data
    }
    products = [
        ("Гидронасос основной", "HY-240-01", "KOMATSU", "hydraulics", "148500.00", True),
        ("Гидромотор поворота", "HM-180-24", "HITACHI", "hydraulics", "92400.00", True),
        ("Клапан распределительный", "VR-082-17", "VOLVO", "hydraulics", "38700.00", True),
        ("Каток опорный однобортный", "UC-110-53", "KOMATSU", "undercarriage", "18600.00", True),
        ("Башмак гусеничный 600 мм", "UC-600-88", "HYUNDAI", "undercarriage", "7350.00", True),
        ("Звёздочка ведущая", "UC-230-42", "CAT", "undercarriage", "24900.00", False),
        ("Редуктор хода в сборе", "FD-320-06", "HITACHI", "final-drives", "216000.00", True),
        ("Сателлит редуктора", "FD-040-29", "VOLVO", "final-drives", "12800.00", True),
        ("Ремкомплект двигателя", "EN-120-54", "KOMATSU", "engine", "16400.00", True),
        ("Фильтр воздушный", "FL-076-31", "CAT", "filters", "3950.00", True),
    ]
    Product.objects.bulk_create(
        [
            Product(
                name=name,
                sku=sku,
                brand=brand,
                category=categories[slug],
                price=Decimal(price),
                in_stock=in_stock,
            )
            for name, sku, brand, slug, price, in_stock in products
        ]
    )


class Migration(migrations.Migration):
    dependencies = [("store", "0001_initial")]

    operations = [
        migrations.RunPython(ensure_sample_catalog, migrations.RunPython.noop)
    ]
