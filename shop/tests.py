from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import CartItem, Category, Product, Profile


class ShopAccountAndCartTests(TestCase):
    def test_customer_registration_creates_customer_profile(self):
        response = self.client.post(reverse("shop:register"), {
            "username": "buyer",
            "password1": "Strong-pass-123",
            "password2": "Strong-pass-123",
            "role": "customer",
        })

        self.assertEqual(response.status_code, 302)
        user = User.objects.get(username="buyer")
        self.assertEqual(Profile.objects.get(user=user).role, "customer")

    def test_seller_registration_and_dashboard_access(self):
        self.client.post(reverse("shop:register"), {
            "username": "seller",
            "password1": "Strong-pass-123",
            "password2": "Strong-pass-123",
            "role": "seller",
        })

        response = self.client.get(reverse("shop:seller_dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Кабінет продавця")

    def test_cart_is_stored_separately_for_each_user(self):
        first = User.objects.create_user("first", password="Strong-pass-123")
        Profile.objects.create(user=first, role="customer")
        second = User.objects.create_user("second", password="Strong-pass-123")
        Profile.objects.create(user=second, role="customer")

        self.client.login(username="first", password="Strong-pass-123")
        response = self.client.post(reverse("shop:cart_add"), {"item": "demo:1"})
        self.assertTrue(response.json()["ok"])
        self.assertEqual(CartItem.objects.get(user=first).quantity, 1)

        self.client.logout()
        self.client.login(username="second", password="Strong-pass-123")
        cart_response = self.client.get(reverse("shop:cart"))
        self.assertNotContains(cart_response, "Навушники AirBeat Pro")
        self.assertFalse(CartItem.objects.filter(user=second).exists())

    def test_category_filter_only_returns_matching_demo_category(self):
        response = self.client.get(reverse("shop:home"), {"category": "Аудіо"})

        self.assertContains(response, "Навушники AirBeat Pro")
        self.assertNotContains(response, "Смарт-годинник Nova S2")

    def test_seller_can_add_product(self):
        seller = User.objects.create_user("owner", password="Strong-pass-123")
        Profile.objects.create(user=seller, role="seller")
        self.client.login(username="owner", password="Strong-pass-123")
        gadgets, _ = Category.objects.get_or_create(name="Гаджети")
        computers, _ = Category.objects.get_or_create(name="Комп'ютери")

        response = self.client.post(reverse("shop:seller_dashboard"), {
            "name": "Тестовий товар",
            "description": "Опис",
            "price": "999.00",
            "old_price": "",
            "categories": [gadgets.pk, computers.pk],
            "stock": "5",
            "is_featured": "on",
        })

        self.assertEqual(response.status_code, 302)
        product = Product.objects.get(name="Тестовий товар")
        self.assertEqual(product.owner, seller)
        self.assertEqual(set(product.categories.values_list("name", flat=True)), {"Гаджети", "Комп'ютери"})
