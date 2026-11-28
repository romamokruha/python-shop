from django.core.exceptions import ValidationError
from django.db import models
from django.conf import settings


def validate_image_size(image):
    max_size = 2 * 1024 * 1024
    if image.size > max_size:
        raise ValidationError("Image size should not exceed 2MB.")


class Category(models.Model):
    name = models.CharField(max_length=60, unique=True, verbose_name="Назва")

    class Meta:
        ordering = ["name"]
        verbose_name = "Категорія"
        verbose_name_plural = "Категорії"

    def __str__(self):
        return self.name


class Product(models.Model):
    name = models.CharField(max_length=120, verbose_name="Назва товару")
    description = models.TextField(blank=True, verbose_name="Опис")
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Ціна")
    old_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, verbose_name="Стара ціна")
    image = models.ImageField(
        upload_to="product_images/",
        validators=[validate_image_size],
        blank=True,
        null=True,
        verbose_name="Зображення",
    )
    category = models.CharField(max_length=60, default="Інше", verbose_name="Основна категорія")
    categories = models.ManyToManyField(Category, blank=True, related_name="products", verbose_name="Категорії")
    seller = models.CharField(max_length=100, default="Orange Store")
    stock = models.PositiveIntegerField(default=10)
    is_featured = models.BooleanField(default=False)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="products",
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.name


class Profile(models.Model):
    ROLE_CUSTOMER = "customer"
    ROLE_SELLER = "seller"
    ROLE_CHOICES = (
        (ROLE_CUSTOMER, "Покупець"),
        (ROLE_SELLER, "Продавець"),
    )

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default=ROLE_CUSTOMER)

    def __str__(self):
        return f"{self.user.username} ({self.get_role_display()})"


class CartItem(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="cart_items",
    )
    item_key = models.CharField(max_length=140)
    quantity = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ["pk"]
        unique_together = ("user", "item_key")

    def __str__(self):
        return f"{self.user.username}: {self.item_key} x {self.quantity}"