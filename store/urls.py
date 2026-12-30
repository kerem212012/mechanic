from django.contrib.auth.views import LogoutView
from django.urls import path, reverse_lazy

from . import views

app_name = "store"

urlpatterns = [
    path("", views.home, name="home"),
    path("categories/", views.categories, name="categories"),
    path("catalog/", views.catalog, name="catalog"),
    path("search/", views.article_search, name="article_search"),
    path("delivery/", views.info_page, {"page": "delivery"}, name="delivery"),
    path("about/", views.info_page, {"page": "about"}, name="about"),
    path("contacts/", views.info_page, {"page": "contacts"}, name="contacts"),
    path("login/", views.StoreLoginView.as_view(), name="login"),
    path("register/", views.register, name="register"),
    path("profile/", views.profile, name="profile"),
    path("admin-panel/", views.admin_panel, name="admin_panel"),
    path("admin-panel/products/", views.manage_products, name="manage_products"),
    path("admin-panel/products/add/", views.add_product, name="add_product"),
    path(
        "admin-panel/products/<int:product_id>/edit/",
        views.edit_product,
        name="edit_product",
    ),
    path(
        "admin-panel/categories/",
        views.manage_categories,
        name="manage_categories",
    ),
    path("admin-panel/categories/add/", views.add_category, name="add_category"),
    path(
        "admin-panel/categories/<int:category_id>/edit/",
        views.edit_category,
        name="edit_category",
    ),
    path("admin-panel/orders/", views.manage_orders, name="manage_orders"),
    path("admin-panel/orders/add/", views.add_order, name="add_order"),
    path(
        "admin-panel/orders/<int:order_id>/edit/",
        views.edit_order,
        name="edit_order",
    ),
    path(
        "admin-panel/parts-requests/",
        views.manage_parts_requests,
        name="manage_parts_requests",
    ),
    path(
        "admin-panel/page-descriptions/",
        views.edit_page_descriptions,
        name="edit_page_descriptions",
    ),
    path("favorites/", views.favorites, name="favorites"),
    path(
        "favorites/toggle/<int:product_id>/",
        views.toggle_favorite,
        name="toggle_favorite",
    ),
    path("recently-viewed/", views.recently_viewed, name="recently_viewed"),
    path("orders/", views.order_history, name="order_history"),
    path("orders/<int:order_id>/", views.order_detail, name="order_detail"),
    path("checkout/", views.checkout, name="checkout"),
    path(
        "logout/",
        LogoutView.as_view(next_page=reverse_lazy("store:home")),
        name="logout",
    ),
    path("catalog/<int:product_id>/", views.product_detail, name="product_detail"),
    path("cart/", views.cart, name="cart"),
    path("cart/add/<int:product_id>/", views.add_to_cart, name="add_to_cart"),
    path(
        "cart/update/<int:product_id>/",
        views.update_cart,
        name="update_cart",
    ),
]
