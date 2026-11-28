from django.urls import path

from . import views

app_name = "shop"

urlpatterns = [
    path("", views.home, name="home"),
    path("product/<int:product_id>/", views.product_detail, name="product_detail"),
    path("cart/", views.cart, name="cart"),
    path("cart/add/", views.cart_add, name="cart_add"),
    path("cart/update/", views.cart_update, name="cart_update"),
    path("favorites/", views.favorites, name="favorites"),
    path("favorites/toggle/", views.favorite_toggle, name="favorite_toggle"),
    path("register/", views.register, name="register"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("seller/", views.seller_dashboard, name="seller_dashboard"),
    path("seller/product/<int:product_id>/delete/", views.seller_delete_product, name="seller_delete_product"),
]
