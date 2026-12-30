from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.staticfiles import finders
from django.test import TestCase
from django.urls import reverse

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


class StorefrontTests(TestCase):
    def test_customer_registration_creates_nonstaff_account_and_signs_in(self):
        response = self.client.post(
            reverse("store:register"),
            {
                "username": "parts-customer",
                "email": "customer@example.com",
                "password1": "M3chanic!Unique47291",
                "password2": "M3chanic!Unique47291",
            },
        )

        user = get_user_model().objects.get(username="parts-customer")
        self.assertRedirects(response, reverse("store:home"))
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertEqual(
            self.client.session["_auth_user_id"],
            str(user.pk),
        )

    def test_customer_login_and_post_logout(self):
        user = get_user_model().objects.create_user(
            username="existing-customer",
            password="M3chanic!Unique47291",
        )
        login_response = self.client.post(
            reverse("store:login"),
            {"username": user.username, "password": "M3chanic!Unique47291"},
        )

        self.assertRedirects(login_response, reverse("store:home"))
        self.assertContains(
            self.client.get(reverse("store:home")),
            user.username,
        )
        self.assertEqual(self.client.get(reverse("store:logout")).status_code, 405)

        logout_response = self.client.post(reverse("store:logout"))

        self.assertRedirects(logout_response, reverse("store:home"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_guest_header_links_to_login_and_registration(self):
        response = self.client.get(reverse("store:home"))

        self.assertContains(
            response,
            f'href="{reverse("store:login")}"',
        )
        self.assertContains(
            response,
            f'href="{reverse("store:register")}"',
        )

    def test_profile_requires_login_and_allows_account_updates(self):
        profile_url = reverse("store:profile")
        response = self.client.get(profile_url)

        self.assertRedirects(
            response,
            f"{reverse('store:login')}?next={profile_url}",
        )

        user = get_user_model().objects.create_user(
            username="profile-customer",
            email="before@example.com",
            password="M3chanic!Unique47291",
        )
        self.client.force_login(user)
        profile_response = self.client.get(profile_url)

        self.assertEqual(profile_response.status_code, 200)
        self.assertContains(profile_response, "Личные данные")
        self.assertContains(profile_response, "Изменить пароль")
        self.assertNotContains(profile_response, "Панель администратора")
        self.assertContains(
            self.client.get(reverse("store:home")),
            f'href="{profile_url}">profile-customer</a>',
        )

        details_response = self.client.post(
            profile_url,
            {
                "form_type": "details",
                "username": "updated-customer",
                "email": "after@example.com",
            },
        )
        self.assertRedirects(details_response, profile_url)
        user.refresh_from_db()
        self.assertEqual(user.username, "updated-customer")
        self.assertEqual(user.email, "after@example.com")

        password_response = self.client.post(
            profile_url,
            {
                "form_type": "password",
                "old_password": "M3chanic!Unique47291",
                "new_password1": "An0ther!SecurePassword#987",
                "new_password2": "An0ther!SecurePassword#987",
            },
        )
        self.assertRedirects(password_response, profile_url)
        user.refresh_from_db()
        self.assertTrue(user.check_password("An0ther!SecurePassword#987"))
        self.assertIn("_auth_user_id", self.client.session)

        admin_user = get_user_model().objects.create_superuser(
            username="profile-admin",
            email="admin@example.com",
            password="M3chanic!Unique47291",
        )
        self.client.force_login(admin_user)
        admin_profile_response = self.client.get(profile_url)
        self.assertContains(
            admin_profile_response,
            f'href="{reverse("store:admin_panel")}">Панель администратора</a>',
        )

    def test_favorites_are_user_scoped_and_can_be_toggled(self):
        product = Product.objects.get(sku="HY-240-01")
        user = get_user_model().objects.create_user(
            username="favorite-customer",
            password="M3chanic!Unique47291",
        )
        other_user = get_user_model().objects.create_user(
            username="other-favorite-customer",
            password="M3chanic!Unique47291",
        )
        self.client.force_login(user)
        toggle_url = reverse("store:toggle_favorite", args=[product.pk])

        response = self.client.post(
            toggle_url,
            {"next": reverse("store:product_detail", args=[product.pk])},
        )

        self.assertRedirects(
            response,
            reverse("store:product_detail", args=[product.pk]),
        )
        self.assertTrue(Favorite.objects.filter(user=user, product=product).exists())
        self.assertEqual(
            self.client.get(reverse("store:favorites")).context["products"].count(),
            1,
        )

        response = self.client.post(toggle_url, {"next": "https://example.com/"})
        self.assertRedirects(response, reverse("store:favorites"))
        self.assertFalse(Favorite.objects.filter(user=user, product=product).exists())
        self.assertEqual(
            self.client.get(reverse("store:favorites")).context["products"].count(),
            0,
        )
        self.assertFalse(Favorite.objects.filter(user=other_user).exists())

    def test_recently_viewed_updates_per_customer(self):
        product = Product.objects.get(sku="HY-240-01")
        user = get_user_model().objects.create_user(
            username="recent-customer",
            password="M3chanic!Unique47291",
        )
        self.client.force_login(user)
        detail_url = reverse("store:product_detail", args=[product.pk])

        self.client.get(detail_url)
        first_viewed_at = RecentlyViewed.objects.get(
            user=user,
            product=product,
        ).viewed_at
        self.client.get(detail_url)

        self.assertEqual(
            RecentlyViewed.objects.filter(user=user, product=product).count(),
            1,
        )
        self.assertGreaterEqual(
            RecentlyViewed.objects.get(user=user, product=product).viewed_at,
            first_viewed_at,
        )
        self.assertContains(
            self.client.get(reverse("store:recently_viewed")),
            product.name,
        )

    def test_saved_equipment_delete_is_scoped_to_current_customer(self):
        user = get_user_model().objects.create_user(
            username="equipment-customer",
            password="M3chanic!Unique47291",
        )
        other_user = get_user_model().objects.create_user(
            username="other-equipment-customer",
            password="M3chanic!Unique47291",
        )
        equipment = SavedEquipment.objects.create(
            user=other_user,
            manufacturer="CASE",
            model_name="580",
        )
        self.client.force_login(user)

        response = self.client.post(
            reverse("store:profile"),
            {"form_type": "equipment_delete", "equipment_id": equipment.pk},
        )

        self.assertEqual(response.status_code, 404)
        self.assertTrue(SavedEquipment.objects.filter(pk=equipment.pk).exists())

        response = self.client.post(
            reverse("store:profile"),
            {
                "form_type": "equipment_add",
                "manufacturer": "CASE",
                "model_name": "580",
                "year": "2020",
                "notes": "Моя машина",
            },
        )
        self.assertRedirects(response, reverse("store:profile"))
        self.assertTrue(
            SavedEquipment.objects.filter(
                user=user,
                manufacturer="CASE",
                model_name="580",
            ).exists()
        )

    def test_checkout_saves_pending_order_snapshots_and_clears_cart(self):
        product = Product.objects.get(sku="HY-240-01")
        product.price = Decimal("12.34")
        product.in_stock = True
        product.quote_only = False
        original_product_name = product.name
        original_product_sku = product.sku
        product.save()
        user = get_user_model().objects.create_user(
            username="checkout-customer",
            first_name="Иван",
            last_name="Петров",
            password="M3chanic!Unique47291",
        )
        self.client.force_login(user)
        session = self.client.session
        session["cart"] = {str(product.pk): 2}
        session.save()
        checkout_url = reverse("store:checkout")

        checkout_response = self.client.get(checkout_url)
        self.assertEqual(
            checkout_response.context["form"]["customer_name"].value(),
            "Иван Петров",
        )
        response = self.client.post(
            checkout_url,
            {
                "customer_name": "Иван Петров",
                "phone": "+7 (999) 123-45-67",
                "city": "Москва",
                "address": "ул. Тестовая, 1",
                "comment": "Позвонить перед доставкой",
            },
        )

        order = Order.objects.get(user=user)
        item = OrderItem.objects.get(order=order)
        self.assertRedirects(
            response,
            reverse("store:order_detail", args=[order.pk]),
        )
        self.assertEqual(order.status, Order.Status.PENDING)
        self.assertEqual(order.total, Decimal("24.68"))
        self.assertEqual(item.product_name, product.name)
        self.assertEqual(item.sku, product.sku)
        self.assertEqual(item.unit_price, Decimal("12.34"))
        self.assertEqual(self.client.session["cart"], {})

        product.name = "Updated catalog name"
        product.sku = "HY-240-UPDATED"
        product.price = Decimal("99.99")
        product.save()
        item.refresh_from_db()
        self.assertEqual(item.product_name, original_product_name)
        self.assertEqual(item.sku, original_product_sku)
        self.assertEqual(item.unit_price, Decimal("12.34"))
        history_response = self.client.get(reverse("store:order_history"))
        self.assertEqual(
            history_response.context["orders"][0].total,
            Decimal("24.68"),
        )

    def test_checkout_rejects_invalid_phone_without_creating_order_or_clearing_cart(self):
        product = Product.objects.get(sku="HY-240-01")
        product.in_stock = True
        product.quote_only = False
        product.save()
        user = get_user_model().objects.create_user(
            username="invalid-checkout-customer",
            password="M3chanic!Unique47291",
        )
        self.client.force_login(user)
        session = self.client.session
        session["cart"] = {str(product.pk): 1}
        session.save()

        response = self.client.post(
            reverse("store:checkout"),
            {
                "customer_name": "Покупатель",
                "phone": "123",
                "city": "Москва",
                "address": "ул. Тестовая, 1",
                "comment": "",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Order.objects.count(), 0)
        self.assertEqual(self.client.session["cart"], {str(product.pk): 1})
        self.assertContains(response, "Укажите номер телефона целиком.")

    def test_checkout_redirects_to_cart_when_a_product_is_out_of_stock(self):
        product = Product.objects.get(sku="HY-240-01")
        product.in_stock = False
        product.quote_only = False
        product.save()
        user = get_user_model().objects.create_user(
            username="out-of-stock-customer",
            password="M3chanic!Unique47291",
        )
        self.client.force_login(user)
        session = self.client.session
        session["cart"] = {str(product.pk): 1}
        session.save()

        response = self.client.get(reverse("store:checkout"))

        self.assertRedirects(response, reverse("store:cart"))
        self.assertEqual(Order.objects.count(), 0)
        self.assertEqual(self.client.session["cart"], {str(product.pk): 1})

    def test_customers_cannot_view_another_customers_order(self):
        user = get_user_model().objects.create_user(
            username="order-owner",
            password="M3chanic!Unique47291",
        )
        other_user = get_user_model().objects.create_user(
            username="order-visitor",
            password="M3chanic!Unique47291",
        )
        order = Order.objects.create(
            user=user,
            customer_name="Владелец",
            phone="+79991234567",
            city="Москва",
            address="Адрес",
        )
        self.client.force_login(other_user)

        response = self.client.get(
            reverse("store:order_detail", args=[order.pk])
        )

        self.assertEqual(response.status_code, 404)

    def test_admin_login_page_is_branded_and_admin_dashboard_is_protected(self):
        login_response = self.client.get(reverse("admin:login"))

        self.assertEqual(login_response.status_code, 200)
        self.assertContains(login_response, "Вход в панель управления")
        self.assertContains(login_response, 'name="username"')
        self.assertContains(login_response, 'name="password"')
        self.assertContains(login_response, 'name="csrfmiddlewaretoken"')

        dashboard_response = self.client.get(reverse("admin:index"))

        self.assertEqual(dashboard_response.status_code, 302)
        self.assertIn(reverse("admin:login"), dashboard_response.url)

        admin_user = get_user_model().objects.create_superuser(
            username="dashboard-admin",
            email="dashboard-admin@example.com",
            password="M3chanic!Unique47291",
        )
        self.client.force_login(admin_user)
        dashboard_response = self.client.get(reverse("admin:index"))

        self.assertEqual(dashboard_response.status_code, 200)
        self.assertContains(dashboard_response, "УПРАВЛЕНИЕ МАГАЗИНОМ")
        self.assertContains(
            dashboard_response,
            f'href="{reverse("admin:store_product_changelist")}"',
        )

    def test_custom_admin_panel_is_staff_only_and_shows_store_summary(self):
        panel_url = reverse("store:admin_panel")
        customer = get_user_model().objects.create_user(
            username="panel-customer",
            password="M3chanic!Unique47291",
        )
        self.client.force_login(customer)

        customer_response = self.client.get(panel_url)

        self.assertEqual(customer_response.status_code, 302)
        self.assertIn(reverse("store:login"), customer_response.url)

        admin_user = get_user_model().objects.create_superuser(
            username="panel-admin",
            email="panel-admin@example.com",
            password="M3chanic!Unique47291",
        )
        self.client.force_login(admin_user)

        admin_response = self.client.get(panel_url)

        self.assertEqual(admin_response.status_code, 200)
        self.assertContains(admin_response, "Панель администратора")
        self.assertContains(admin_response, "Последние заказы")
        self.assertContains(admin_response, "Добавить товар")
        self.assertContains(
            admin_response,
            f'href="{reverse("store:manage_products")}"',
        )
        self.assertContains(
            self.client.get(reverse("admin:store_product_changelist")),
            'name="form-0-price"',
        )
        self.assertEqual(
            self.client.get(reverse("admin:store_product_add")).status_code,
            200,
        )
        self.assertEqual(
            self.client.get(reverse("admin:store_order_changelist")).status_code,
            200,
        )
        self.assertContains(admin_response, "Изменить описания страниц")
        self.assertEqual(
            self.client.get(
                reverse("admin:store_pagedescription_changelist")
            ).status_code,
            200,
        )
        self.assertContains(
            admin_response,
            f'href="{reverse("store:edit_page_descriptions")}"',
        )

    def test_custom_management_pages_list_and_add_store_records(self):
        admin_user = get_user_model().objects.create_superuser(
            username="custom-management-admin",
            email="custom-management-admin@example.com",
            password="M3chanic!Unique47291",
        )
        self.client.force_login(admin_user)

        pages = (
            ("manage_products", "Товары"),
            ("add_product", "Добавить товар"),
            ("manage_categories", "Категории"),
            ("add_category", "Добавить категорию"),
            ("manage_orders", "Заказы"),
            ("add_order", "Добавить заказ"),
            ("manage_parts_requests", "Заявки на подбор"),
        )
        for route_name, heading in pages:
            with self.subTest(page=route_name):
                response = self.client.get(reverse(f"store:{route_name}"))
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, heading)

        category = Category.objects.first()
        product_response = self.client.post(
            reverse("store:add_product"),
            {
                "category": category.pk,
                "name": "Проверочный товар",
                "sku": "CUSTOM-MGMT-001",
                "brand": "Механик",
                "price": "123.45",
                "in_stock": "on",
            },
        )
        self.assertRedirects(
            product_response,
            reverse("store:manage_products"),
        )
        self.assertTrue(Product.objects.filter(sku="CUSTOM-MGMT-001").exists())

        category_response = self.client.post(
            reverse("store:add_category"),
            {
                "name": "Проверочная категория",
                "slug": "custom-management-category",
                "description": "Категория для проверки пользовательской формы.",
                "icon": "⚙",
            },
        )
        self.assertRedirects(
            category_response,
            reverse("store:manage_categories"),
        )
        self.assertTrue(
            Category.objects.filter(slug="custom-management-category").exists()
        )

        order_response = self.client.post(
            reverse("store:add_order"),
            {
                "customer_name": "Проверочный покупатель",
                "phone": "+7 999 123-45-67",
                "city": "Москва",
                "address": "Тестовый адрес",
                "comment": "",
                "status": Order.Status.PENDING,
            },
        )
        self.assertRedirects(order_response, reverse("store:manage_orders"))
        self.assertTrue(
            Order.objects.filter(
                customer_name="Проверочный покупатель"
            ).exists()
        )

    def test_page_description_editor_requires_permission_and_saves_changes(self):
        editor_url = reverse("store:edit_page_descriptions")
        unauthorized_staff = get_user_model().objects.create_user(
            username="copy-editor-without-permissions",
            password="M3chanic!Unique47291",
            is_staff=True,
        )
        self.client.force_login(unauthorized_staff)
        self.assertEqual(self.client.get(editor_url).status_code, 403)

        admin_user = get_user_model().objects.create_superuser(
            username="page-description-editor",
            email="page-description-editor@example.com",
            password="M3chanic!Unique47291",
        )
        self.client.force_login(admin_user)
        page_description = PageDescription.objects.get(
            page=PageDescription.Page.HOME
        )
        about_section = PageSection.objects.get(
            page_description__page=PageDescription.Page.ABOUT,
            title="Подбор запчастей",
        )
        response = self.client.get(editor_url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Сохранить изменения")
        self.assertContains(response, "Каталог и наличие")
        formset = response.context["formset"]
        section_formset = response.context["section_formset"]
        form_data = {}
        for model_formset in (formset, section_formset):
            for field_name in model_formset.management_form.fields:
                management_field = model_formset.management_form[field_name]
                form_data[management_field.html_name] = str(
                    management_field.value()
                )
            for form in model_formset.forms:
                for field_name in form.fields:
                    bound_field = form[field_name]
                    if field_name == "id":
                        value = form.instance.pk
                    else:
                        value = getattr(form.instance, field_name)
                    if (
                        model_formset.prefix == "descriptions"
                        and form.instance.pk == page_description.pk
                        and field_name == "description"
                    ):
                        value = "Обновлённое описание главной страницы."
                    if (
                        model_formset.prefix == "sections"
                        and form.instance.pk == about_section.pk
                        and field_name == "title"
                    ):
                        value = "Подбор комплектующих"
                    if (
                        model_formset.prefix == "sections"
                        and form.instance.pk == about_section.pk
                        and field_name == "text"
                    ):
                        value = "Новый текст карточки."
                    form_data[bound_field.html_name] = str(value)

        save_response = self.client.post(editor_url, form_data)

        self.assertRedirects(save_response, editor_url)
        page_description.refresh_from_db()
        self.assertEqual(
            page_description.description,
            "Обновлённое описание главной страницы.",
        )
        about_section.refresh_from_db()
        self.assertEqual(about_section.title, "Подбор комплектующих")
        self.assertEqual(about_section.text, "Новый текст карточки.")
        about_response = self.client.get(reverse("store:about"))
        self.assertContains(about_response, "Подбор комплектующих")
        self.assertContains(about_response, "Новый текст карточки.")

    def test_catalog_add_product_button_requires_product_add_permission(self):
        catalog_url = reverse("store:catalog")
        guest_response = self.client.get(catalog_url)

        self.assertNotContains(guest_response, "Добавить товар")

        admin_user = get_user_model().objects.create_superuser(
            username="catalog-product-admin",
            email="catalog-product-admin@example.com",
            password="M3chanic!Unique47291",
        )
        self.client.force_login(admin_user)
        admin_response = self.client.get(catalog_url)

        self.assertContains(admin_response, "Добавить товар")
        self.assertContains(
            admin_response,
            f'href="{reverse("store:add_product")}"',
        )

    def test_editing_a_page_description_changes_the_public_page(self):
        page_description = PageDescription.objects.get(page=PageDescription.Page.HOME)
        admin_user = get_user_model().objects.create_superuser(
            username="copy-editor",
            email="copy-editor@example.com",
            password="M3chanic!Unique47291",
        )
        self.client.force_login(admin_user)

        edit_url = reverse(
            "admin:store_pagedescription_change",
            args=[page_description.pk],
        )
        edit_response = self.client.post(
            edit_url,
            {
                "page": PageDescription.Page.HOME,
                "description": "Обновлённое описание главной страницы.",
                "_save": "Сохранить",
            },
        )

        self.assertEqual(edit_response.status_code, 302)
        page_description.refresh_from_db()
        self.assertEqual(
            page_description.description,
            "Обновлённое описание главной страницы.",
        )

        response = self.client.get(reverse("store:home"))

        self.assertContains(response, "Обновлённое описание главной страницы.")
        self.assertNotContains(
            response,
            "Поставляем детали для экскаваторов, бульдозеров и погрузчиков.",
        )

    def test_homepage_shows_catalog_and_categories(self):
        response = self.client.get(reverse("store:home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Каталог запчастей")
        self.assertContains(response, "Гидравлика")
        self.assertContains(response, "5177788")
        self.assertContains(
            response,
            'class="header-search" action="/catalog/" method="get"',
        )
        self.assertContains(
            response,
            f'href="{reverse("store:categories")}">Поиск по артикулу</a>',
        )

    def test_categories_page_lists_every_category(self):
        response = self.client.get(reverse("store:categories"))

        self.assertEqual(response.status_code, 200)
        for category_name in Category.objects.values_list("name", flat=True):
            with self.subTest(category=category_name):
                self.assertContains(response, category_name)

    def test_information_pages_are_available_from_header_navigation(self):
        pages = (
            ("delivery", "Доставка и оплата", "Доставляем запчасти по России"),
            ("about", "О компании", "помогаем подобрать деталь"),
            ("contacts", "Контакты", "8 800 555-35-35"),
        )
        for page_name, title, content in pages:
            with self.subTest(page=page_name):
                response = self.client.get(reverse(f"store:{page_name}"))

                self.assertEqual(response.status_code, 200)
                self.assertContains(response, title)
                self.assertContains(response, content)
                self.assertContains(response, f'href="{reverse(f"store:{page_name}")}"')

    def test_photo_catalog_items_appear_before_unpictured_demo_products(self):
        home_response = self.client.get(reverse("store:home"))
        catalog_response = self.client.get(reverse("store:catalog"))

        self.assertEqual(
            [product.oem_code for product in home_response.context["products"][:3]],
            ["5177788", "5109989", "5116247"],
        )
        self.assertEqual(
            [product.oem_code for product in catalog_response.context["products"][:3]],
            ["5177788", "5109989", "5116247"],
        )
        self.assertTrue(
            all(
                product.photo
                for product in catalog_response.context["products"][:3]
            )
        )

    def test_product_photos_render_without_overlaid_brand_text(self):
        product = Product.objects.get(oem_code="5177788")
        catalog_response = self.client.get(reverse("store:catalog"))
        detail_response = self.client.get(
            reverse("store:product_detail", args=[product.pk])
        )

        self.assertContains(catalog_response, f'src="/static/{product.photo}"')
        self.assertContains(detail_response, f'src="/static/{product.photo}"')
        self.assertNotContains(catalog_response, "product-card__visual-caption")
        self.assertNotContains(detail_response, "product-detail__brand")

    def test_catalog_menu_shows_live_product_counts(self):
        response = self.client.get(reverse("store:home"))
        category_counts = {
            category.slug: category.product_count
            for category in response.context["categories"]
        }

        self.assertEqual(response.context["catalog_item_count"], 432)
        self.assertEqual(category_counts["hydraulics"], 3)
        self.assertContains(response, "Весь каталог · 432 позиций")

    def test_catalog_page_filters_products(self):
        response = self.client.get(
            reverse("store:catalog"),
            {"category": "hydraulics", "q": "HY-"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["products"]), 1)
        self.assertContains(response, 'id="catalog-search"')
        self.assertContains(response, "HY-240-01")

    def test_catalog_has_filter_for_priced_in_stock_items(self):
        catalog_response = self.client.get(reverse("store:catalog"))
        response = self.client.get(reverse("store:catalog"), {"available": "1"})

        self.assertContains(
            catalog_response, "Товары с ценой и в наличии (432)"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["result_count"], 432)
        self.assertTrue(
            all(
                product.in_stock and not product.quote_only
                for product in response.context["products"]
            )
        )
        self.assertContains(response, "Показать весь каталог")
        self.assertContains(response, 'name="quantity"')
        self.assertContains(response, "В корзину")
        self.assertContains(response, "Временная цена")

    def test_temporary_price_product_can_be_added_with_selected_quantity(self):
        product = Product.objects.get(oem_code="5109989")

        response = self.client.post(
            reverse("store:add_to_cart", args=[product.pk]),
            {"quantity": "2"},
        )

        self.assertRedirects(response, reverse("store:catalog"))
        cart_response = self.client.get(reverse("store:cart"))
        self.assertEqual(cart_response.context["cart_count"], 2)
        self.assertEqual(
            cart_response.context["cart_total"],
            product.price * 2,
        )
        self.assertContains(cart_response, "Временная цена")

    def test_cart_renders_product_photo_and_uses_icon_when_photo_is_missing(self):
        photographed_product = Product.objects.get(oem_code="5177788")
        unpictured_product = Product.objects.filter(photo="").first()
        self.assertIsNotNone(unpictured_product)

        session = self.client.session
        session["cart"] = {
            str(photographed_product.pk): 1,
            str(unpictured_product.pk): 1,
        }
        session.save()

        response = self.client.get(reverse("store:cart"))

        self.assertContains(
            response,
            f'src="/static/{photographed_product.photo}"',
        )
        self.assertContains(response, 'class="cart-line__icon" aria-hidden="true"')

    def test_article_search_page_searches_product_codes(self):
        response = self.client.get(
            reverse("store:article_search"), {"q": "HY-240-01"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["result_count"], 1)
        self.assertContains(response, "HY-240-01")
        self.assertContains(response, 'id="article-query"')

    def test_article_search_page_does_not_list_products_before_search(self):
        response = self.client.get(reverse("store:article_search"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["result_count"], 0)
        self.assertContains(response, "Введите артикул")
        self.assertNotContains(response, "Гидронасос")

    def test_case_catalog_import_preserves_duplicate_codes_and_quote_status(self):
        imported = Product.objects.filter(brand="CASE / New Holland")
        self.assertEqual(imported.count(), 255)
        self.assertEqual(
            imported.filter(oem_code="87452704").count(),
            2,
        )
        self.assertEqual(imported.filter(quote_only=True, in_stock=False).count(), 0)
        temporary_price_items = imported.filter(
            oem_code__in=["5109989", "5116247"],
            in_stock=True,
            quote_only=False,
            price_is_estimate=True,
        )
        self.assertEqual(temporary_price_items.count(), 2)
        self.assertEqual(imported.filter(price_is_estimate=True).count(), 255)
        self.assertEqual(imported.filter(price=0).count(), 0)
        self.assertEqual(imported.filter(photo__startswith="images/case-catalog/").count(), 255)
        photo_paths = imported.values_list("photo", flat=True)
        self.assertTrue(all(finders.find(photo_path) for photo_path in photo_paths))
        self.assertIsNone(imported.get(oem_code="84338714").weight_kg)
        self.assertEqual(imported.get(oem_code="185309A1").fitment, "")

    def test_hydro_import_normalizes_codes_and_skips_incomplete_or_existing_rows(self):
        imported = Product.objects.filter(sku__startswith="AGCAT-")

        self.assertEqual(imported.count(), 167)
        self.assertEqual(imported.get(sku="AGCAT-71137876").oem_code, "71137876")
        self.assertEqual(imported.get(sku="AGCAT-71137876").category.slug, "combines")
        self.assertFalse(imported.filter(sku="AGCAT-4F1029").exists())
        self.assertFalse(imported.filter(sku="AGCAT-168683C1").exists())
        self.assertEqual(
            imported.filter(
                in_stock=True,
                quote_only=False,
                price_is_estimate=True,
                price__gt=0,
            ).count(),
            167,
        )

    def test_catalog_search_matches_alternate_oem_codes(self):
        response = self.client.get(
            reverse("store:catalog"), {"q": "80259983"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["result_count"], 1)
        self.assertContains(response, "703415")
        self.assertContains(response, "images/case-catalog/043.jpg")
        self.assertContains(response, "Временная цена")
        self.assertContains(response, "В корзину")
        self.assertContains(response, "Совместимость")
        self.assertContains(response, "New Holland Cornhead")

    def test_product_detail_page_shows_product_and_related_items(self):
        product = Product.objects.get(sku="HY-240-01")

        response = self.client.get(
            reverse("store:product_detail", args=[product.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["product"], product)
        self.assertContains(response, product.name)
        self.assertContains(response, "Характеристики")
        self.assertContains(response, "Совместимость")
        self.assertContains(response, "Похожие запчасти")

    def test_quote_only_product_cannot_be_added_to_cart(self):
        product = Product.objects.get(oem_code="5177788")
        product.in_stock = False
        product.quote_only = True
        product.save()

        response = self.client.post(
            reverse("store:add_to_cart", args=[product.pk])
        )

        self.assertRedirects(response, reverse("store:catalog"))
        self.assertNotIn(str(product.pk), self.client.session.get("cart", {}))

    def test_product_price_is_shown_when_out_of_stock(self):
        product = Product.objects.get(sku="HY-240-01")
        product.price = Decimal("45.50")
        product.in_stock = False
        product.quote_only = False
        product.save()

        catalog_response = self.client.get(
            reverse("store:catalog"), {"q": product.sku}
        )
        detail_response = self.client.get(
            reverse("store:product_detail", args=[product.pk])
        )

        self.assertContains(catalog_response, "45,50 ₽")
        self.assertContains(detail_response, "45,50 ₽")

    def test_requested_quantity_can_be_added_and_set_in_cart(self):
        product = Product.objects.get(sku="HY-240-01")
        add_url = reverse("store:add_to_cart", args=[product.pk])
        catalog_response = self.client.get(
            reverse("store:catalog"), {"q": product.sku}
        )
        detail_response = self.client.get(
            reverse("store:product_detail", args=[product.pk])
        )

        quantity_input = 'type="number" name="quantity" min="1" value="1" required'
        self.assertContains(catalog_response, quantity_input)
        self.assertContains(detail_response, quantity_input)

        response = self.client.post(add_url, {"quantity": "3"})

        self.assertRedirects(response, reverse("store:catalog"))
        self.assertEqual(self.client.session["cart"][str(product.pk)], 3)

        self.client.post(add_url, {"quantity": "2"})
        self.assertEqual(self.client.session["cart"][str(product.pk)], 5)

        update_response = self.client.post(
            reverse("store:update_cart", args=[product.pk]),
            {"action": "set_quantity", "quantity": "8"},
        )
        self.assertRedirects(update_response, reverse("store:cart"))
        self.assertEqual(self.client.session["cart"][str(product.pk)], 8)

        invalid_response = self.client.post(
            reverse("store:update_cart", args=[product.pk]),
            {"action": "set_quantity", "quantity": "0"},
        )
        self.assertRedirects(invalid_response, reverse("store:cart"))
        self.assertEqual(self.client.session["cart"][str(product.pk)], 8)
        self.assertContains(self.client.get(reverse("store:cart")), 'value="8"')

    def test_invalid_add_quantity_does_not_change_cart(self):
        product = Product.objects.get(sku="HY-240-01")

        response = self.client.post(
            reverse("store:add_to_cart", args=[product.pk]),
            {"quantity": "not-a-number"},
        )

        self.assertRedirects(response, reverse("store:catalog"))
        self.assertNotIn(str(product.pk), self.client.session.get("cart", {}))

    def test_catalog_paginates_products(self):
        response = self.client.get(reverse("store:catalog"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["result_count"], 432)
        self.assertEqual(len(response.context["products"]), 24)
        self.assertEqual(response.context["page_obj"].paginator.num_pages, 18)

    def test_category_page_shows_subcategories_and_section_total(self):
        response = self.client.get(
            reverse("store:catalog"), {"category": "final-drives"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Редукторы хода")
        self.assertContains(response, "Гидромоторы хода")
        self.assertContains(response, "Все товары раздела · 2")
        self.assertEqual(len(response.context["products"]), 2)

    def test_cart_add_and_quantity_updates(self):
        product = Product.objects.get(sku="HY-240-01")

        response = self.client.post(
            reverse("store:add_to_cart", args=[product.pk])
        )
        self.assertRedirects(response, reverse("store:catalog"))

        self.client.post(
            reverse("store:update_cart", args=[product.pk]),
            {"action": "increment"},
        )
        response = self.client.get(reverse("store:cart"))

        self.assertEqual(response.context["cart_count"], 2)
        self.assertEqual(response.context["cart_total"], product.price * 2)
        self.assertContains(response, product.name)

    def test_search_matches_sku(self):
        response = self.client.get(reverse("store:home"), {"q": "HY-240-01"})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "HY-240-01")
        self.assertEqual(len(response.context["products"]), 1)

    def test_category_filter_limits_products(self):
        response = self.client.get(
            reverse("store:home"), {"category": "undercarriage"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["products"])
        self.assertTrue(
            all(
                product.category.slug == "undercarriage"
                or (
                    product.category.parent
                    and product.category.parent.slug == "undercarriage"
                )
                for product in response.context["products"]
            )
        )

    def test_valid_parts_request_is_saved(self):
        response = self.client.post(
            reverse("store:home"),
            {"phone": "+7 (999) 123-45-67", "details": "HY-240-01"},
        )

        self.assertRedirects(response, "/#request", fetch_redirect_response=False)
        self.assertEqual(PartsRequest.objects.count(), 1)
        self.assertEqual(PartsRequest.objects.get().details, "HY-240-01")

    def test_incomplete_phone_is_rejected(self):
        response = self.client.post(
            reverse("store:home"),
            {"phone": "123", "details": "Нужна деталь"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(PartsRequest.objects.count(), 0)
        self.assertContains(response, "Укажите номер телефона целиком.")
