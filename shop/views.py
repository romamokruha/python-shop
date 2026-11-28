from django.contrib import messages
from django.contrib.auth import authenticate, login as auth_login, logout as auth_logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User
from django.db.models import Q
from django.forms import CheckboxSelectMultiple, ModelMultipleChoiceField, ModelForm
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .models import CartItem, Category, Product, Profile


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
    if request.user.is_authenticated:
        return {
            item.item_key: item.quantity
            for item in CartItem.objects.filter(user=request.user)
        }
    return request.session.setdefault("cart", {})


def _favorites(request):
    return request.session.setdefault("favorites", [])


def _profile_for(user):
    profile, _ = Profile.objects.get_or_create(user=user)
    return profile


def _is_seller(user):
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    return _profile_for(user).role == Profile.ROLE_SELLER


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
            "category": product.categories.first().name if product.categories.exists() else product.category,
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
        products = Product.objects.filter(stock__gt=0).filter(
            Q(category__iexact=category) | Q(categories__name__iexact=category)
        ).distinct()
        if query:
            products = products.filter(Q(name__icontains=query) | Q(description__icontains=query))

    categories = list(
        Product.objects.exclude(category="").values_list("category", flat=True).distinct()
    )
    categories_from_model = list(Category.objects.values_list("name", flat=True))
    categories = list(dict.fromkeys(categories + categories_from_model))
    for category_name in ["Аудіо", "Гаджети", "Комп'ютери", "Фототехніка", "Побут"]:
        if category_name not in categories:
            categories.append(category_name)

    demo_products = DEMO_PRODUCTS
    if category:
        demo_products = [item for item in demo_products if item["category"].lower() == category.lower()]
    elif query:
        query_lower = query.lower()
        demo_products = [
            item for item in demo_products
            if query_lower in item["name"].lower() or query_lower in item["category"].lower()
        ]

    context = {
        "products": products[:12],
        "demo_products": demo_products,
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
    if request.user.is_authenticated:
        cart_item, _ = CartItem.objects.get_or_create(
            user=request.user,
            item_key=item_key,
            defaults={"quantity": 0},
        )
        cart_item.quantity += 1
        cart_item.save(update_fields=["quantity"])
        count = sum(CartItem.objects.filter(user=request.user).values_list("quantity", flat=True))
    else:
        cart = _cart(request)
        cart[item_key] = cart.get(item_key, 0) + 1
        request.session.modified = True
        count = sum(cart.values())
    return JsonResponse({"ok": True, "count": count})


@require_POST
def cart_update(request):
    item_key = request.POST.get("item")
    quantity = int(request.POST.get("quantity", 1))
    if request.user.is_authenticated:
        cart_item = CartItem.objects.filter(user=request.user, item_key=item_key).first()
        if cart_item:
            if quantity <= 0:
                cart_item.delete()
            else:
                cart_item.quantity = quantity
                cart_item.save(update_fields=["quantity"])
    else:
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


def register(request):
    if request.user.is_authenticated:
        return redirect("shop:home")

    if request.method == "POST":
        form = UserCreationForm(request.POST)
        role = request.POST.get("role", Profile.ROLE_CUSTOMER)
        if role not in dict(Profile.ROLE_CHOICES):
            role = Profile.ROLE_CUSTOMER
        if form.is_valid():
            user = form.save()
            Profile.objects.create(user=user, role=role)
            auth_login(request, user)
            messages.success(request, "Реєстрація успішна.")
            return redirect("shop:seller_dashboard" if role == Profile.ROLE_SELLER else "shop:home")
    else:
        form = UserCreationForm()
    return render(request, "shop/register.html", {
        "form": form,
        "roles": Profile.ROLE_CHOICES,
    })


def login_view(request):
    if request.user.is_authenticated:
        return redirect("shop:home")

    form = AuthenticationForm(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.get_user()
        auth_login(request, user)
        if _is_seller(user):
            return redirect("shop:seller_dashboard")
        return redirect("shop:home")
    return render(request, "shop/login.html", {"form": form})


@require_POST
def logout_view(request):
    auth_logout(request)
    return redirect("shop:home")


class ProductForm(ModelForm):
    categories = ModelMultipleChoiceField(
        queryset=Category.objects.all(),
        required=False,
        widget=CheckboxSelectMultiple,
        label="Категорії",
        help_text="Можна обрати одну або кілька категорій.",
    )

    class Meta:
        model = Product
        fields = ("name", "description", "price", "old_price", "image", "categories", "stock", "is_featured")
        labels = {
            "name": "Назва товару",
            "description": "Опис",
            "price": "Ціна",
            "old_price": "Стара ціна",
            "image": "Зображення",
            "stock": "Кількість на складі",
            "is_featured": "Рекомендувати товар",
        }
        help_texts = {
            "old_price": "Необов’язково.",
            "stock": "Доступна кількість товару.",
        }


@user_passes_test(_is_seller, login_url="/login/")
def seller_dashboard(request):
    products = Product.objects.filter(owner=request.user) if not request.user.is_superuser else Product.objects.all()

    if request.method == "POST":
        product_id = request.POST.get("product_id")
        if product_id:
            product = get_object_or_404(Product, pk=product_id)
            if not request.user.is_superuser and product.owner_id != request.user.pk:
                messages.error(request, "Цей товар належить іншому продавцю.")
                return redirect("shop:seller_dashboard")
            form = ProductForm(request.POST, request.FILES, instance=product)
        else:
            form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            product = form.save(commit=False)
            if not product.owner_id:
                product.owner = request.user
            product.save()
            form.save_m2m()
            selected_categories = list(product.categories.all())
            if selected_categories:
                product.category = selected_categories[0].name
                product.save(update_fields=["category"])
            elif not product.category:
                product.category = "Інше"
                product.save(update_fields=["category"])
            messages.success(request, "Товар збережено.")
            return redirect("shop:seller_dashboard")
    else:
        form = ProductForm()

    edit_id = request.GET.get("edit")
    edit_product = None
    if edit_id:
        edit_product = get_object_or_404(Product, pk=edit_id)
        if not request.user.is_superuser and edit_product.owner_id != request.user.pk:
            edit_product = None
        elif edit_product:
            form = ProductForm(instance=edit_product)

    return render(request, "shop/seller_dashboard.html", {
        "products": products,
        "form": form,
        "edit_product": edit_product,
        "seller_product_count": products.count(),
        "seller_featured_count": products.filter(is_featured=True).count(),
        "seller_low_stock_count": products.filter(stock__lte=3).count(),
    })


@user_passes_test(_is_seller, login_url="/login/")
@require_POST
def seller_delete_product(request, product_id):
    product = get_object_or_404(Product, pk=product_id)
    if not request.user.is_superuser and product.owner_id != request.user.pk:
        messages.error(request, "Цей товар належить іншому продавцю.")
    else:
        product.delete()
        messages.success(request, "Товар видалено.")
    return redirect("shop:seller_dashboard")
