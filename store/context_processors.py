from .models import PageDescription
from .cart import get_cart_summary


def cart_summary(request):
    return get_cart_summary(request)


def page_description(request):
    match = request.resolver_match
    if match is None:
        return {}

    description = PageDescription.objects.filter(page=match.url_name).values_list(
        "description", flat=True
    ).first()
    return {"page_description": description}
