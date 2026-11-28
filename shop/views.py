from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .models import Product


DEMO_PRODUCTS = [
    {
        "id": 1,
        "name": "Навушники AirBeat Pro",
        "category": "Аудіо",
        "price": "2 499",
        "old_price": "3 199",
        "discount": "-22%",
        "image": "https://images.unsplash.com/photo-1505740420928-5e560c06d30e?auto=format&fit=crop&w=900&q=85",
    },
    {
        "id": 2,
        "name": "Смарт-годинник Nova S2",
        "category": "Гаджети",
        "price": "3 799",
        "old_price": "4 499",
        "discount": "-15%",
        "image": "https://images.unsplash.com/photo-1523275335684-37898b6baf30?auto=format&fit=crop&w=900&q=85",
    },
    {
        "id": 3,
        "name": "Клавіатура Key Mini",
        "category": "Комп'ютери",
        "price": "1 890",
        "old_price": "",
        "discount": "Топ",
        "image": "https://images.unsplash.com/photo-1587829741301-dc798b83add3?auto=format&fit=crop&w=900&q=85",
    },
    {
        "id": 4,
        "name": "Камера Pocket 4K",
        "category": "Фототехніка",
        "price": "8 990",
        "old_price": "10 490",
        "discount": "-14%",
        "image": "https://images.unsplash.com/photo-1516035069371-29a1b244cc32?auto=format&fit=crop&w=900&q=85",
    },
]


def _cart(request):
    return request.session.setdefault("cart", {})


def _favorites(request):
    return request.session.setdefault("favorites", [])


def _get_catalog_item(item_key):
    kind, _, raw_id = item_key.partition(":")
    if kind == "demo":
        product = next((item for item in DEMO_PRODUCTS if str(item["id"]) == raw_id), None)
        if product:
            return {
                "key": item_key,
                "name": product["name"],
                "category": product["category"],
                "price": float(product["price"].replace(" ", "")),
                "image": product["image"],
            }
    if kind == "product":
        try:
            product = Product.objects.get(pk=int(raw_id), stock__gt=0)
        except (Product.DoesNotExist, ValueError):
            return None
        return {
            "key": item_key,
            "name": product.name,
            "category": product.category,
            "price": float(product.price),
            "image": product.image.url if product.image else "",
        }
    return None


def home(request):
    query = request.GET.get("q", "").strip()
    category = request.GET.get("category", "").strip()
    products = Product.objects.filter(stock__gt=0)

    if query:
        products = products.filter(Q(name__icontains=query) | Q(description__icontains=query))
    if category:
        products = products.filter(category__iexact=category)

    categories = list(
        Product.objects.exclude(category="").values_list("category", flat=True).distinct()
    )
    if not categories:
        categories = ["Аудіо", "Гаджети", "Комп'ютери", "Фототехніка", "Побут"]

    context = {
        "products": products[:12],
        "demo_products": DEMO_PRODUCTS,
        "categories": categories,
        "query": query,
        "active_category": category,
        "cart_count": sum(_cart(request).values()),
        "favorite_count": len(_favorites(request)),
        "favorite_keys": _favorites(request),
    }
    return render(request, "shop/home.html", context)


def product_detail(request, product_id):
    product = get_object_or_404(Product, pk=product_id)
    related = Product.objects.filter(category=product.category).exclude(pk=product.pk)[:4]
    item_key = f"product:{product.pk}"
    return render(request, "shop/product_detail.html", {
        "product": product,
        "related": related,
        "item_key": item_key,
        "is_favorite": item_key in _favorites(request),
        "cart_count": sum(_cart(request).values()),
        "favorite_count": len(_favorites(request)),
    })


@require_POST
def cart_add(request):
    item_key = request.POST.get("item")
    item = _get_catalog_item(item_key)
    if not item:
        return JsonResponse({"ok": False, "error": "Товар не знайдено"}, status=404)
    cart = _cart(request)
    cart[item_key] = cart.get(item_key, 0) + 1
    request.session.modified = True
    return JsonResponse({"ok": True, "count": sum(cart.values())})


@require_POST
def cart_update(request):
    item_key = request.POST.get("item")
    quantity = int(request.POST.get("quantity", 1))
    cart = _cart(request)
    if quantity <= 0:
        cart.pop(item_key, None)
    elif item_key in cart:
        cart[item_key] = quantity
    request.session.modified = True
    return redirect("shop:cart")


def cart(request):
    items = []
    total = 0
    for item_key, quantity in _cart(request).items():
        item = _get_catalog_item(item_key)
        if item:
            item["quantity"] = quantity
            item["subtotal"] = item["price"] * quantity
            total += item["subtotal"]
            items.append(item)
    return render(request, "shop/cart.html", {
        "items": items,
        "total": total,
        "cart_count": sum(_cart(request).values()),
        "favorite_count": len(_favorites(request)),
    })


@require_POST
def favorite_toggle(request):
    item_key = request.POST.get("item")
    item = _get_catalog_item(item_key)
    if not item:
        return JsonResponse({"ok": False, "error": "Товар не знайдено"}, status=404)
    favorites = _favorites(request)
    if item_key in favorites:
        favorites.remove(item_key)
        active = False
    else:
        favorites.append(item_key)
        active = True
    request.session.modified = True
    return JsonResponse({"ok": True, "active": active, "count": len(favorites)})


def favorites(request):
    items = [_get_catalog_item(key) for key in _favorites(request)]
    items = [item for item in items if item]
    return render(request, "shop/favorites.html", {
        "items": items,
        "cart_count": sum(_cart(request).values()),
        "favorite_count": len(_favorites(request)),
    })
