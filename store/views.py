from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Case, Count, IntegerField, Q, Value, When
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .cart import get_cart_lines
from .forms import PartsRequestForm
from .models import Category, Product


INFO_PAGES = {
    "delivery": {
        "title": "Доставка и оплата",
        "eyebrow": "ПОКУПАТЕЛЯМ",
        "intro": (
            "Доставляем запчасти по России транспортными компаниями. "
            "Условия доставки и оплаты можно уточнить у специалиста."
        ),
        "sections": [
            {
                "title": "Доставка по России",
                "text": (
                    "Отправляем заказы транспортными компаниями. Срок и стоимость "
                    "зависят от направления и состава заказа — уточните их при "
                    "оформлении."
                ),
            },
            {
                "title": "Оплата заказа",
                "text": (
                    "Способ оплаты согласуется со специалистом до подтверждения "
                    "заказа. Для позиций с пометкой «Цена по запросу» стоимость "
                    "также уточняется отдельно."
                ),
            },
        ],
    },
    "about": {
        "title": "О компании",
        "eyebrow": "МЕХАНИК",
        "intro": (
            "Поставляем запчасти и комплектующие для спецтехники и помогаем "
            "подобрать деталь по артикулу или модели машины."
        ),
        "sections": [
            {
                "title": "Подбор запчастей",
                "text": (
                    "В каталоге представлены детали для экскаваторов, "
                    "бульдозеров, погрузчиков и другой техники. Если не уверены "
                    "в совместимости, отправьте артикул или описание машины — "
                    "специалист поможет с подбором."
                ),
            },
            {
                "title": "Каталог и наличие",
                "text": (
                    "Условия и стоимость некоторых позиций уточняются по запросу. "
                    "Свяжитесь с нами, чтобы проверить информацию по нужной детали."
                ),
            },
        ],
    },
    "contacts": {
        "title": "Контакты",
        "eyebrow": "МЫ НА СВЯЗИ",
        "intro": "Свяжитесь с нами по телефону или оставьте заявку на подбор запчасти.",
        "sections": [
            {
                "title": "Телефон",
                "text": "8 800 555-35-35",
            },
            {
                "title": "График работы",
                "text": "Москва · Пн–Пт, 9:00–18:00",
            },
        ],
    },
}


def category_product_filter(category):
    if category.parent_id:
        return Q(category=category)
    return Q(category=category) | Q(category__parent=category)


def catalog_products():
    return (
        Product.objects.select_related("category")
        .annotate(
            photo_priority=Case(
                When(photo="", then=Value(1)),
                default=Value(0),
                output_field=IntegerField(),
            )
        )
        .order_by("photo_priority", "photo", "name")
    )


def info_page(request, page):
    return render(
        request,
        "store/info_page.html",
        {"page": INFO_PAGES[page], "page_key": page},
    )


def article_search(request):
    query = request.GET.get("q", "").strip()
    products = catalog_products()
    if query:
        products = products.filter(
            Q(sku__icontains=query)
            | Q(oem_code__icontains=query)
            | Q(alternate_codes__icontains=query)
        )
    else:
        products = products.none()

    page_obj = Paginator(products, 24).get_page(request.GET.get("page"))
    return render(
        request,
        "store/article_search.html",
        {
            "query": query,
            "page_obj": page_obj,
            "products": page_obj.object_list,
            "result_count": page_obj.paginator.count,
        },
    )


def home(request):
    form = PartsRequestForm()
    if request.method == "POST":
        form = PartsRequestForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Заявка отправлена. Скоро свяжемся с вами.")
            return redirect("/#request")

    categories = Category.objects.filter(parent__isnull=True).annotate(
        product_count=Count("products", distinct=True)
        + Count("children__products", distinct=True)
    )
    products = catalog_products()
    query = request.GET.get("q", "").strip()
    category_slug = request.GET.get("category", "").strip()

    if query:
        products = products.filter(
            Q(name__icontains=query)
            | Q(sku__icontains=query)
            | Q(brand__icontains=query)
            | Q(oem_code__icontains=query)
            | Q(alternate_codes__icontains=query)
            | Q(fitment__icontains=query)
        )
    if category_slug:
        category = get_object_or_404(Category, slug=category_slug)
        products = products.filter(category_product_filter(category))

    context = {
        "categories": categories,
        "products": products.distinct(),
        "catalog_item_count": Product.objects.count(),
        "query": query,
        "selected_category": category_slug,
        "form": form,
    }
    return render(request, "store/home.html", context)


def catalog(request):
    categories = Category.objects.filter(parent__isnull=True).annotate(
        product_count=Count("products", distinct=True)
        + Count("children__products", distinct=True)
    )
    products = catalog_products()
    query = request.GET.get("q", "").strip()
    category_slug = request.GET.get("category", "").strip()
    selected_category_obj = None
    selected_category_parent = None
    selected_subcategory = ""
    selected_category_count = 0

    if query:
        products = products.filter(
            Q(name__icontains=query)
            | Q(sku__icontains=query)
            | Q(brand__icontains=query)
            | Q(oem_code__icontains=query)
            | Q(alternate_codes__icontains=query)
            | Q(fitment__icontains=query)
        )
    if category_slug:
        selected_category_obj = get_object_or_404(
            Category.objects.select_related("parent"), slug=category_slug
        )
        selected_category_parent = (
            selected_category_obj.parent or selected_category_obj
        )
        selected_subcategory = (
            selected_category_obj.slug if selected_category_obj.parent_id else ""
        )
        selected_category_count = Product.objects.filter(
            category_product_filter(selected_category_parent)
        ).count()
        products = products.filter(category_product_filter(selected_category_obj))

    subcategories = (
        selected_category_parent.children.annotate(
            product_count=Count("products", distinct=True)
        )
        if selected_category_parent
        else Category.objects.none()
    )
    page_obj = Paginator(products, 24).get_page(request.GET.get("page"))

    context = {
        "categories": categories,
        "subcategories": subcategories,
        "products": page_obj.object_list,
        "page_obj": page_obj,
        "result_count": page_obj.paginator.count,
        "query": query,
        "selected_category_slug": category_slug,
        "selected_category": (
            selected_category_parent.slug if selected_category_parent else ""
        ),
        "selected_category_parent": selected_category_parent,
        "selected_subcategory_obj": (
            selected_category_obj if selected_category_obj.parent_id else None
        )
        if selected_category_obj
        else None,
        "selected_category_count": selected_category_count,
        "selected_subcategory": selected_subcategory,
        "catalog_item_count": Product.objects.count(),
    }
    return render(request, "store/catalog.html", context)


def product_detail(request, product_id):
    product = get_object_or_404(
        Product.objects.select_related("category", "category__parent"),
        pk=product_id,
    )
    category = product.category.parent or product.category
    related_products = (
        Product.objects.select_related("category")
        .filter(category_product_filter(category))
        .exclude(pk=product.pk)
        .order_by("photo", "name")[:4]
    )
    return render(
        request,
        "store/product_detail.html",
        {
            "product": product,
            "category": category,
            "selected_subcategory": (
                product.category if product.category.parent_id else None
            ),
            "related_products": related_products,
        },
    )


def cart(request):
    return render(request, "store/cart.html", {"cart_lines": get_cart_lines(request)})


@require_POST
def add_to_cart(request, product_id):
    product = get_object_or_404(Product, pk=product_id)
    if product.quote_only:
        messages.info(request, "Стоимость этой позиции уточняется по запросу.")
        return redirect("store:catalog")
    if not product.in_stock:
        messages.info(request, "Эта позиция доступна под заказ.")
        return redirect("store:catalog")

    cart_items = request.session.get("cart", {})
    if not isinstance(cart_items, dict):
        cart_items = {}
    key = str(product.pk)
    quantity = cart_items.get(key, 0)
    cart_items[key] = (quantity if isinstance(quantity, int) else 0) + 1
    request.session["cart"] = cart_items
    messages.success(request, "Товар добавлен в корзину.")
    return redirect("store:catalog")


@require_POST
def update_cart(request, product_id):
    product = get_object_or_404(Product, pk=product_id)
    if product.quote_only:
        messages.error(
            request, "Позицию с ценой по запросу нельзя добавить в корзину."
        )
        return redirect("store:cart")
    cart_items = request.session.get("cart", {})
    if not isinstance(cart_items, dict):
        cart_items = {}
    key = str(product.pk)
    quantity = cart_items.get(key, 0)
    quantity = quantity if isinstance(quantity, int) and quantity > 0 else 0
    action = request.POST.get("action")

    if action == "increment":
        cart_items[key] = quantity + 1
    elif action == "decrement" and quantity > 1:
        cart_items[key] = quantity - 1
    elif action in {"decrement", "remove"}:
        cart_items.pop(key, None)
    else:
        messages.error(request, "Не удалось обновить корзину.")
        return redirect("store:cart")

    request.session["cart"] = cart_items
    return redirect("store:cart")
