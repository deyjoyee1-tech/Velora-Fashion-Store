
from django.urls import path
from . import views
from . import ai_views

urlpatterns = [
    path('', views.home, name='home'),
    path('shop/', views.shop, name='shop'),
    path('product/<int:product_id>/', views.product_detail, name='product_detail'),

    path('account/register/', views.register_view, name='register'),
    path('account/login/', views.login_view, name='login'),
    path('account/logout/', views.logout_view, name='logout'),
    path('account/profile/', views.profile_view, name='profile'),

    path('cart/', views.cart_view, name='cart'),
    path('cart/add/<int:product_id>/', views.cart_add, name='cart_add'),
    path('cart/update/<int:item_id>/', views.cart_update, name='cart_update'),
    path('cart/remove/<int:item_id>/', views.cart_remove, name='cart_remove'),

    path('wishlist/', views.wishlist_view, name='wishlist'),
    path('wishlist/toggle/<int:product_id>/', views.wishlist_toggle, name='wishlist_toggle'),

    path('checkout/', views.checkout, name='checkout'),
    path(
    'payment/razorpay/verify/<int:order_id>/',
    views.verify_razorpay_payment,
    name='verify_razorpay_payment'
),
    path('orders/', views.orders, name='orders'),
    path('orders/success/<int:order_id>/', views.order_success, name='order_success'),
path(
    'orders/<int:order_id>/request/',
    views.submit_order_request,
    name='submit_order_request'
),
    # VÊLORA AI
    path('ai/chat/', ai_views.ai_chat, name='ai_chat'),
]
