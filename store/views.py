from decimal import Decimal

from django.contrib.admin.views.decorators import staff_member_required
from django.contrib import messages
from django.contrib.auth import login, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.views import LoginView
from django.core.exceptions import PermissionDenied
from django.forms import modelformset_factory
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import (
    BooleanField,
    Case,
    Count,
    Exists,
    IntegerField,
    OuterRef,
    Prefetch,
    Q,
    Value,
    When,
)
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .cart import get_cart_lines
from .forms import (
    CategoryManagementForm,
    CheckoutForm,
    OrderManagementForm,
    PageDescriptionForm,
    PageSectionForm,
    PartsRequestForm,
    ProductManagementForm,
    SavedEquipmentForm,
    StoreAuthenticationForm,
    StoreProfileForm,
    StoreUserCreationForm,
)
from .models import (
    Category,
    Favorite,
    Order,
    OrderItem,
    PageDescription,
    PageSection,
    PartsRequest,
    Product,
    RecentlyViewed,
    SavedEquipment,
)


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


def catalog_products(user=None):
    products = (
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
    if user and user.is_authenticated:
        products = products.annotate(
            is_favorite=Exists(
                Favorite.objects.filter(user=user, product_id=OuterRef("pk"))
            )
        )
    else:
        products = products.annotate(
            is_favorite=Value(False, output_field=BooleanField())
        )
    return products


def info_page(request, page):
    page_content = INFO_PAGES[page].copy()
    page_content["sections"] = PageSection.objects.filter(
        page_description__page=page
    )
    return render(
        request,
        "store/info_page.html",
        {"page": page_content, "page_key": page},
    )


class StoreLoginView(LoginView):
    template_name = "store/login.html"
    authentication_form = StoreAuthenticationForm
    redirect_authenticated_user = True
    next_page = reverse_lazy("store:home")


def register(request):
    if request.user.is_authenticated:
        return redirect("store:home")

    form = StoreUserCreationForm(
        request.POST if request.method == "POST" else None
    )
    if request.method == "POST":
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Аккаунт создан. Добро пожаловать!")
            return redirect("store:home")

    return render(request, "store/register.html", {"form": form})


@login_required
def profile(request):
    details_form = StoreProfileForm(instance=request.user)
    password_form = PasswordChangeForm(request.user)
    equipment_form = SavedEquipmentForm()

    if request.method == "POST":
        form_type = request.POST.get("form_type")
        if form_type == "details":
            details_form = StoreProfileForm(
                request.POST,
                instance=request.user,
            )
            if details_form.is_valid():
                details_form.save()
                messages.success(request, "Данные профиля сохранены.")
                return redirect("store:profile")
        elif form_type == "password":
            password_form = PasswordChangeForm(request.user, request.POST)
            if password_form.is_valid():
                user = password_form.save()
                update_session_auth_hash(request, user)
                messages.success(request, "Пароль успешно изменён.")
                return redirect("store:profile")
        elif form_type == "equipment_add":
            equipment_form = SavedEquipmentForm(request.POST)
            if equipment_form.is_valid():
                equipment = equipment_form.save(commit=False)
                equipment.user = request.user
                equipment.save()
                messages.success(request, "Техника добавлена в профиль.")
                return redirect("store:profile")
        elif form_type == "equipment_delete":
            equipment = get_object_or_404(
                SavedEquipment,
                pk=request.POST.get("equipment_id"),
                user=request.user,
            )
            equipment.delete()
            messages.success(request, "Техника удалена из профиля.")
            return redirect("store:profile")
        else:
            return HttpResponseBadRequest("Неизвестное действие профиля.")

    return render(
        request,
        "store/profile.html",
        {
            "details_form": details_form,
            "password_form": password_form,
            "equipment_form": equipment_form,
            "equipment_list": SavedEquipment.objects.filter(user=request.user),
            "favorite_count": Favorite.objects.filter(user=request.user).count(),
            "order_count": Order.objects.filter(user=request.user).count(),
            "recently_viewed": RecentlyViewed.objects.filter(
                user=request.user
            ).select_related("product", "product__category")[:4],
        },
    )


@staff_member_required(login_url="store:login")
def admin_panel(request):
    return render(
        request,
        "store/admin_panel.html",
        {
            "product_count": Product.objects.count(),
            "category_count": Category.objects.count(),
            "order_count": Order.objects.count(),
            "pending_order_count": Order.objects.filter(
                status=Order.Status.PENDING
            ).count(),
            "parts_request_count": PartsRequest.objects.count(),
            "page_description_count": PageDescription.objects.count(),
            "recent_orders": Order.objects.select_related("user")[:5],
        },
    )


@staff_member_required(login_url="store:login")
def edit_page_descriptions(request):
    can_view = request.user.has_perm(
        "store.view_pagedescription"
    ) or request.user.has_perm("store.change_pagedescription")
    can_change = request.user.has_perm("store.change_pagedescription")
    if not can_view:
        raise PermissionDenied
    if request.method == "POST" and not can_change:
        raise PermissionDenied

    descriptions = PageDescription.objects.all()
    sections = PageSection.objects.select_related("page_description").order_by(
        "page_description__page",
        "position",
        "pk",
    )
    context = {"can_change": can_change}
    if can_change:
        page_description_formset = modelformset_factory(
            PageDescription,
            form=PageDescriptionForm,
            extra=0,
        )
        page_section_formset = modelformset_factory(
            PageSection,
            form=PageSectionForm,
            extra=0,
        )
        formset = page_description_formset(
            request.POST if request.method == "POST" else None,
            queryset=descriptions,
            prefix="descriptions",
        )
        section_formset = page_section_formset(
            request.POST if request.method == "POST" else None,
            queryset=sections,
            prefix="sections",
        )
        descriptions_valid = formset.is_valid()
        sections_valid = section_formset.is_valid()
        if (
            request.method == "POST"
            and descriptions_valid
            and sections_valid
        ):
            with transaction.atomic():
                formset.save()
                section_formset.save()
            messages.success(request, "Тексты страниц сохранены.")
            return redirect("store:edit_page_descriptions")
        context["formset"] = formset
        context["section_formset"] = section_formset
    else:
        context["page_descriptions"] = descriptions
        context["page_sections"] = sections

    return render(request, "store/page_descriptions.html", context)


def _require_management_permission(request, *permissions):
    if not any(request.user.has_perm(permission) for permission in permissions):
        raise PermissionDenied


def _management_form(
    request,
    form_class,
    instance,
    permission,
    title,
    list_url,
    success_message,
):
    _require_management_permission(request, permission)
    form = form_class(
        request.POST if request.method == "POST" else None,
        instance=instance,
    )
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, success_message)
        return redirect(list_url)
    return render(
        request,
        "store/admin_manage_form.html",
        {
            "form": form,
            "title": title,
            "list_url": reverse(list_url),
        },
    )


@staff_member_required(login_url="store:login")
def manage_products(request):
    _require_management_permission(
        request,
        "store.view_product",
        "store.change_product",
    )
    products = Product.objects.select_related("category").order_by("name")
    query = request.GET.get("q", "").strip()
    if query:
        products = products.filter(
            Q(name__icontains=query)
            | Q(sku__icontains=query)
            | Q(oem_code__icontains=query)
            | Q(brand__icontains=query)
        )
    return render(
        request,
        "store/admin_manage_list.html",
        {
            "kind": "products",
            "page_obj": Paginator(products, 25).get_page(
                request.GET.get("page")
            ),
            "query": query,
            "can_add": request.user.has_perm("store.add_product"),
            "can_change": request.user.has_perm("store.change_product"),
        },
    )


@staff_member_required(login_url="store:login")
def add_product(request):
    return _management_form(
        request,
        ProductManagementForm,
        None,
        "store.add_product",
        "Добавить товар",
        "store:manage_products",
        "Товар добавлен.",
    )


@staff_member_required(login_url="store:login")
def edit_product(request, product_id):
    product = get_object_or_404(Product, pk=product_id)
    return _management_form(
        request,
        ProductManagementForm,
        product,
        "store.change_product",
        "Редактировать товар",
        "store:manage_products",
        "Изменения товара сохранены.",
    )


@staff_member_required(login_url="store:login")
def manage_categories(request):
    _require_management_permission(
        request,
        "store.view_category",
        "store.change_category",
    )
    categories = Category.objects.select_related("parent").annotate(
        product_count=Count("products", distinct=True)
    )
    return render(
        request,
        "store/admin_manage_list.html",
        {
            "kind": "categories",
            "categories": categories,
            "can_add": request.user.has_perm("store.add_category"),
            "can_change": request.user.has_perm("store.change_category"),
        },
    )


@staff_member_required(login_url="store:login")
def add_category(request):
    return _management_form(
        request,
        CategoryManagementForm,
        None,
        "store.add_category",
        "Добавить категорию",
        "store:manage_categories",
        "Категория добавлена.",
    )


@staff_member_required(login_url="store:login")
def edit_category(request, category_id):
    category = get_object_or_404(Category, pk=category_id)
    return _management_form(
        request,
        CategoryManagementForm,
        category,
        "store.change_category",
        "Редактировать категорию",
        "store:manage_categories",
        "Изменения категории сохранены.",
    )


@staff_member_required(login_url="store:login")
def manage_orders(request):
    _require_management_permission(
        request,
        "store.view_order",
        "store.change_order",
    )
    orders = Order.objects.prefetch_related("items")
    return render(
        request,
        "store/admin_manage_list.html",
        {
            "kind": "orders",
            "page_obj": Paginator(orders, 25).get_page(
                request.GET.get("page")
            ),
            "can_add": request.user.has_perm("store.add_order"),
            "can_change": request.user.has_perm("store.change_order"),
        },
    )


@staff_member_required(login_url="store:login")
def add_order(request):
    return _management_form(
        request,
        OrderManagementForm,
        None,
        "store.add_order",
        "Добавить заказ",
        "store:manage_orders",
        "Заказ добавлен.",
    )


@staff_member_required(login_url="store:login")
def edit_order(request, order_id):
    order = get_object_or_404(Order, pk=order_id)
    return _management_form(
        request,
        OrderManagementForm,
        order,
        "store.change_order",
        "Редактировать заказ",
        "store:manage_orders",
        "Изменения заказа сохранены.",
    )


@staff_member_required(login_url="store:login")
def manage_parts_requests(request):
    _require_management_permission(
        request,
        "store.view_partsrequest",
        "store.change_partsrequest",
    )
    return render(
        request,
        "store/admin_manage_list.html",
        {
            "kind": "parts_requests",
            "parts_requests": PartsRequest.objects.all(),
        },
    )


@login_required
def favorites(request):
    products = catalog_products(request.user).filter(
        favorited_by__user=request.user
    )
    return render(request, "store/favorites.html", {"products": products})


@login_required
def recently_viewed(request):
    viewed_products = (
        RecentlyViewed.objects.filter(user=request.user)
        .select_related("product", "product__category")
        .order_by("-viewed_at")
    )
    return render(
        request,
        "store/recently_viewed.html",
        {"viewed_products": viewed_products},
    )


@login_required
@require_POST
def toggle_favorite(request, product_id):
    product = get_object_or_404(Product, pk=product_id)
    favorite, created = Favorite.objects.get_or_create(
        user=request.user,
        product=product,
    )
    if created:
        messages.success(request, "Товар добавлен в избранное.")
    else:
        favorite.delete()
        messages.info(request, "Товар удалён из избранного.")

    next_url = request.POST.get("next", "")
    if not url_has_allowed_host_and_scheme(
        next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        next_url = reverse("store:favorites")
    return redirect(next_url)


def article_search(request):
    query = request.GET.get("q", "").strip()
    products = catalog_products(request.user)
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
    products = catalog_products(request.user)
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


def categories(request):
    categories = Category.objects.filter(parent__isnull=True).annotate(
        product_count=Count("products", distinct=True)
        + Count("children__products", distinct=True)
    ).prefetch_related(
        Prefetch(
            "children",
            queryset=Category.objects.annotate(
                product_count=Count("products", distinct=True)
            ),
            to_attr="subcategories",
        )
    )
    return render(request, "store/categories.html", {"categories": categories})


def catalog(request):
    categories = Category.objects.filter(parent__isnull=True).annotate(
        product_count=Count("products", distinct=True)
        + Count("children__products", distinct=True)
    )
    products = catalog_products(request.user)
    query = request.GET.get("q", "").strip()
    category_slug = request.GET.get("category", "").strip()
    available_only = request.GET.get("available") == "1"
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
    if available_only:
        products = products.filter(in_stock=True, quote_only=False)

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
        "available_only": available_only,
        "priced_in_stock_count": Product.objects.filter(
            in_stock=True, quote_only=False
        ).count(),
    }
    return render(request, "store/catalog.html", context)


def product_detail(request, product_id):
    product = get_object_or_404(
        Product.objects.select_related("category", "category__parent"),
        pk=product_id,
    )
    category = product.category.parent or product.category
    related_products = (
        catalog_products(request.user)
        .filter(category_product_filter(category))
        .exclude(pk=product.pk)
        .order_by("photo", "name")[:4]
    )
    if request.user.is_authenticated:
        RecentlyViewed.objects.update_or_create(
            user=request.user,
            product=product,
            defaults={"viewed_at": timezone.now()},
        )
        product.is_favorite = Favorite.objects.filter(
            user=request.user,
            product=product,
        ).exists()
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


@login_required
def checkout(request):
    cart_items = request.session.get("cart", {})
    cart_lines = get_cart_lines(request)
    if (
        not isinstance(cart_items, dict)
        or not cart_items
        or len(cart_lines) != len(cart_items)
    ):
        messages.error(
            request,
            "Корзина пуста или содержит недоступные позиции. Проверьте её перед оформлением.",
        )
        return redirect("store:cart")
    if any(not line["product"].in_stock for line in cart_lines):
        messages.error(
            request,
            "В корзине есть товары, которых сейчас нет в наличии. Проверьте её перед оформлением.",
        )
        return redirect("store:cart")

    initial_name = request.user.get_full_name().strip() or request.user.get_username()
    form = CheckoutForm(
        request.POST or None,
        initial={"customer_name": initial_name},
    )
    if request.method == "POST" and form.is_valid():
        product_ids = [line["product"].pk for line in cart_lines]
        with transaction.atomic():
            products = list(
                Product.objects.select_for_update().filter(pk__in=product_ids)
            )
            products_by_id = {product.pk: product for product in products}
            if len(products_by_id) != len(product_ids) or any(
                not products_by_id[product_id].in_stock
                or products_by_id[product_id].quote_only
                for product_id in product_ids
            ) or any(
                products_by_id[line["product"].pk].price != line["product"].price
                for line in cart_lines
                if line["product"].pk in products_by_id
            ):
                messages.error(
                    request,
                    "Наличие или цена товаров изменились. Проверьте корзину и попробуйте снова.",
                )
                return redirect("store:cart")

            order = Order.objects.create(
                user=request.user,
                customer_name=form.cleaned_data["customer_name"],
                phone=form.cleaned_data["phone"],
                city=form.cleaned_data["city"],
                address=form.cleaned_data["address"],
                comment=form.cleaned_data["comment"],
            )
            OrderItem.objects.bulk_create(
                [
                    OrderItem(
                        order=order,
                        product=products_by_id[line["product"].pk],
                        product_name=products_by_id[line["product"].pk].name,
                        sku=products_by_id[line["product"].pk].sku,
                        quantity=line["quantity"],
                        unit_price=products_by_id[line["product"].pk].price,
                    )
                    for line in cart_lines
                ]
            )

        request.session["cart"] = {}
        messages.success(
            request,
            "Заказ сохранён. Менеджер свяжется с вами для подтверждения и согласования оплаты.",
        )
        return redirect("store:order_detail", order_id=order.pk)

    return render(
        request,
        "store/checkout.html",
        {
            "form": form,
            "cart_lines": cart_lines,
            "cart_total": sum(
                (line["line_total"] for line in cart_lines),
                start=Decimal("0.00"),
            ),
        },
    )


@login_required
def order_history(request):
    orders = Order.objects.filter(user=request.user).prefetch_related("items")
    return render(request, "store/order_history.html", {"orders": orders})


@login_required
def order_detail(request, order_id):
    order = get_object_or_404(
        Order.objects.prefetch_related("items"),
        pk=order_id,
        user=request.user,
    )
    return render(request, "store/order_detail.html", {"order": order})


@require_POST
def add_to_cart(request, product_id):
    product = get_object_or_404(Product, pk=product_id)
    if product.quote_only:
        messages.info(request, "Стоимость этой позиции уточняется по запросу.")
        return redirect("store:catalog")
    if not product.in_stock:
        messages.info(request, "Эта позиция доступна под заказ.")
        return redirect("store:catalog")

    try:
        quantity_to_add = int(request.POST.get("quantity", "1"))
    except (TypeError, ValueError):
        quantity_to_add = 0
    if quantity_to_add < 1:
        messages.error(request, "Укажите количество не меньше 1.")
        return redirect("store:catalog")

    cart_items = request.session.get("cart", {})
    if not isinstance(cart_items, dict):
        cart_items = {}
    key = str(product.pk)
    quantity = cart_items.get(key, 0)
    cart_items[key] = (
        quantity if isinstance(quantity, int) and quantity > 0 else 0
    ) + quantity_to_add
    request.session["cart"] = cart_items
    messages.success(request, f"Добавлено в корзину: {quantity_to_add} шт.")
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
    elif action == "set_quantity":
        try:
            new_quantity = int(request.POST.get("quantity", ""))
        except (TypeError, ValueError):
            new_quantity = 0
        if new_quantity < 1:
            messages.error(request, "Укажите количество не меньше 1.")
            return redirect("store:cart")
        cart_items[key] = new_quantity
    elif action == "decrement" and quantity > 1:
        cart_items[key] = quantity - 1
    elif action in {"decrement", "remove"}:
        cart_items.pop(key, None)
    else:
        messages.error(request, "Не удалось обновить корзину.")
        return redirect("store:cart")

    request.session["cart"] = cart_items
    return redirect("store:cart")
