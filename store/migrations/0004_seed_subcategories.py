from django.db import migrations


SUBCATEGORIES = [
    ("hydraulics", "Насосы гидравлические", "hydraulic-pumps", "Насосы и насосные узлы", "◉"),
    ("hydraulics", "Гидромоторы", "hydraulic-motors", "Гидравлические моторы", "◉"),
    ("hydraulics", "Клапаны и распределители", "hydraulic-valves", "Управление гидросистемой", "⚙"),
    ("undercarriage", "Катки и ролики", "track-rollers", "Опорные и поддерживающие катки", "◉"),
    ("undercarriage", "Башмаки гусеничные", "track-shoes", "Гусеничные башмаки и цепи", "⌁"),
    ("undercarriage", "Звёздочки ведущие", "sprockets", "Ведущие звёздочки", "⚙"),
    ("final-drives", "Редукторы хода", "travel-reducers", "Редукторы хода в сборе", "⚙"),
    ("final-drives", "Гидромоторы хода", "travel-motors", "Моторы хода и комплектующие", "◉"),
    ("final-drives", "Запчасти редуктора поворота", "swing-reducer-parts", "Детали редуктора поворота", "⚙"),
    ("final-drives", "В сборе с гидромотором", "motor-assemblies", "Редукторы и моторы в сборе", "▤"),
    ("engine", "Детали двигателя", "engine-parts", "Узлы и детали двигателя", "▤"),
    ("filters", "Фильтры техники", "filter-consumables", "Фильтры и расходные материалы", "⬡"),
]

PRODUCT_CATEGORIES = {
    "HY-240-01": "hydraulic-pumps",
    "HM-180-24": "hydraulic-motors",
    "VR-082-17": "hydraulic-valves",
    "UC-110-53": "track-rollers",
    "UC-600-88": "track-shoes",
    "UC-230-42": "sprockets",
    "FD-320-06": "travel-reducers",
    "FD-040-29": "swing-reducer-parts",
    "EN-120-54": "engine-parts",
    "FL-076-31": "filter-consumables",
}


def add_subcategories(apps, schema_editor):
    Category = apps.get_model("store", "Category")
    Product = apps.get_model("store", "Product")
    child_categories = {}

    for parent_slug, name, slug, description, icon in SUBCATEGORIES:
        parent = Category.objects.get(slug=parent_slug)
        child, _ = Category.objects.get_or_create(
            slug=slug,
            defaults={
                "name": name,
                "description": description,
                "icon": icon,
                "parent": parent,
            },
        )
        child_categories[slug] = child

    for sku, category_slug in PRODUCT_CATEGORIES.items():
        Product.objects.filter(sku=sku).update(
            category=child_categories[category_slug]
        )


class Migration(migrations.Migration):
    dependencies = [("store", "0003_category_parent")]

    operations = [
        migrations.RunPython(add_subcategories, migrations.RunPython.noop)
    ]
