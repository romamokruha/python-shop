from django.core.exceptions import ValidationError
from django.db import models


def validate_image_size(image):
    max_size = 2 * 1024 * 1024
    if image.size > max_size:
        raise ValidationError("Image size should not exceed 2MB.")


class Product(models.Model):
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    old_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    image = models.ImageField(
        upload_to="product_images/",
        validators=[validate_image_size],
        blank=True,
        null=True,
    )
    category = models.CharField(max_length=60, default="Інше")
    seller = models.CharField(max_length=100, default="Orange Store")
    stock = models.PositiveIntegerField(default=10)
    is_featured = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.name