from decimal import Decimal

from .models import Product


def get_cart_lines(request):
    cart = request.session.get("cart", {})
    if not isinstance(cart, dict):
        return []

    lines = []
    for product in Product.objects.filter(pk__in=cart.keys(), quote_only=False):
        quantity = cart.get(str(product.pk), 0)
        if isinstance(quantity, int) and quantity > 0:
            lines.append(
                {
                    "product": product,
                    "quantity": quantity,
                    "line_total": product.price * quantity,
                }
            )
    return lines


def get_cart_summary(request):
    lines = get_cart_lines(request)
    return {
        "cart_count": sum(line["quantity"] for line in lines),
        "cart_total": sum(
            (line["line_total"] for line in lines), Decimal("0.00")
        ),
    }
