from django.urls import path

from . import views

app_name = "store"

urlpatterns = [
    path("", views.home, name="home"),
    path("catalog/", views.catalog, name="catalog"),
    path("search/", views.article_search, name="article_search"),
    path("delivery/", views.info_page, {"page": "delivery"}, name="delivery"),
    path("about/", views.info_page, {"page": "about"}, name="about"),
    path("contacts/", views.info_page, {"page": "contacts"}, name="contacts"),
    path("catalog/<int:product_id>/", views.product_detail, name="product_detail"),
    path("cart/", views.cart, name="cart"),
    path("cart/add/<int:product_id>/", views.add_to_cart, name="add_to_cart"),
    path(
        "cart/update/<int:product_id>/",
        views.update_cart,
        name="update_cart",
    ),
]
