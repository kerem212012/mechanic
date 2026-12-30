from django.contrib.auth.views import LogoutView
from django.urls import path, reverse_lazy

from . import views

app_name = "store"

urlpatterns = [
    path("", views.home, name="home"),
    path("catalog/", views.catalog, name="catalog"),
    path("search/", views.article_search, name="article_search"),
    path("delivery/", views.info_page, {"page": "delivery"}, name="delivery"),
    path("about/", views.info_page, {"page": "about"}, name="about"),
    path("contacts/", views.info_page, {"page": "contacts"}, name="contacts"),
    path("login/", views.StoreLoginView.as_view(), name="login"),
    path("register/", views.register, name="register"),
    path("profile/", views.profile, name="profile"),
    path("admin-panel/", views.admin_panel, name="admin_panel"),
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
