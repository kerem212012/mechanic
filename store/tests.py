from django.contrib.staticfiles import finders
from django.test import TestCase
from django.urls import reverse

from .models import PartsRequest, Product


class StorefrontTests(TestCase):
    def test_homepage_shows_catalog_and_categories(self):
        response = self.client.get(reverse("store:home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Каталог запчастей")
        self.assertContains(response, "Гидравлика")
        self.assertContains(response, "5177788")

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
        self.assertTrue(
            all(
                product.photo
                for product in catalog_response.context["products"][:3]
            )
        )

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
        self.assertEqual(imported.filter(quote_only=True, in_stock=False).count(), 255)
        self.assertEqual(imported.filter(price=0).count(), 255)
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
            imported.filter(quote_only=True, in_stock=False, price=0).count(),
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
        self.assertContains(response, "Цена по запросу")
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

        response = self.client.post(
            reverse("store:add_to_cart", args=[product.pk])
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
