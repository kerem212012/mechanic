from django.db import migrations


PAGE_DESCRIPTIONS = {
    "home": (
        "Поставляем детали для экскаваторов, бульдозеров и погрузчиков. "
        "Помогаем подобрать нужное по артикулу и модели."
    ),
    "catalog": (
        "Найдите деталь по названию, артикулу или марке. "
        "Поможем проверить совместимость."
    ),
    "article_search": (
        "Введите артикул, OEM-код или номер производителя — "
        "проверим запчасть в каталоге."
    ),
    "delivery": (
        "Доставляем запчасти по России транспортными компаниями. "
        "Условия доставки и оплаты можно уточнить у специалиста."
    ),
    "about": (
        "Поставляем запчасти и комплектующие для спецтехники и помогаем "
        "подобрать деталь по артикулу или модели машины."
    ),
    "contacts": (
        "Свяжитесь с нами по телефону или оставьте заявку на подбор запчасти."
    ),
    "login": "Введите имя пользователя и пароль, чтобы продолжить.",
    "register": "Зарегистрируйтесь, чтобы пользоваться личным кабинетом.",
    "profile": "Управляйте данными аккаунта, техникой и заказами.",
    "favorites": "Сохранённые запчасти всегда под рукой.",
    "recently_viewed": "История товаров, страницы которых вы открывали.",
    "order_history": "Статусы и состав оформленных заказов.",
    "checkout": (
        "Оставьте контактные данные — менеджер подтвердит наличие "
        "и согласует доставку и оплату."
    ),
}


def seed_page_descriptions(apps, schema_editor):
    PageDescription = apps.get_model("store", "PageDescription")
    PageDescription.objects.bulk_create(
        [
            PageDescription(page=page, description=description)
            for page, description in PAGE_DESCRIPTIONS.items()
        ]
    )


class Migration(migrations.Migration):
    dependencies = [
        ("store", "0011_pagedescription"),
    ]

    operations = [
        migrations.RunPython(
            seed_page_descriptions,
            migrations.RunPython.noop,
        ),
    ]
