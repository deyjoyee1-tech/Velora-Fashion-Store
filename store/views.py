
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .models import (
    Category,
    CartItem,
    Order,
    OrderItem,
    Product,
    WishlistItem,
)


def home(request):
    products = Product.objects.filter(
        is_available=True,
        category__is_active=True
    ).select_related('category').order_by('-created_at')[:8]

    categories = Category.objects.filter(is_active=True)

    return render(request, 'store/index.html', {
        'products': products,
        'categories': categories,
    })


def shop(request):
    products = Product.objects.filter(
        is_available=True,
        category__is_active=True
    ).select_related('category')

    categories = Category.objects.filter(is_active=True)

    category = request.GET.get('category', 'all').strip().lower()
    search = request.GET.get('search', '').strip()

    if category != 'all':
        products = products.filter(category__slug=category)

    if search:
        products = products.filter(
            Q(name__icontains=search)
            | Q(description__icontains=search)
            | Q(category__name__icontains=search)
        )

    selected_category = categories.filter(slug=category).first()

    return render(request, 'store/shop.html', {
        'products': products.order_by('-created_at'),
        'categories': categories,
        'category': category,
        'category_name': selected_category.name if selected_category else 'All Collections',
        'search': search,
    })


def product_detail(request, product_id):
    product = get_object_or_404(
        Product.objects.select_related('category'),
        pk=product_id,
        is_available=True
    )

    related = Product.objects.filter(
        category=product.category,
        category__is_active=True,
        is_available=True
    ).exclude(pk=product.pk)[:4]

    return render(request, 'store/product_detail.html', {
        'product': product,
        'related': related,
    })


def register_view(request):
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        email = request.POST.get('email', '').strip()

        if form.is_valid():
            user = form.save(commit=False)
            user.email = email
            user.save()

            login(request, user)
            messages.success(request, 'Your VÊLORA account has been created.')

            return redirect('home')
    else:
        form = UserCreationForm()

    return render(request, 'store/register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:
            login(request, user)
            return redirect(request.GET.get('next') or 'home')

        messages.error(request, 'Username or password is incorrect.')

    return render(request, 'store/login.html')


@require_POST
def logout_view(request):
    logout(request)
    messages.success(request, 'You have been logged out.')
    return redirect('home')


@login_required
def cart_view(request):
    items = CartItem.objects.filter(
        user=request.user
    ).select_related('product')

    subtotal = sum(
        (item.line_total for item in items),
        Decimal('0.00')
    )

    shipping = (
        Decimal('0.00')
        if subtotal == 0 or subtotal >= Decimal('1999.00')
        else Decimal('99.00')
    )

    return render(request, 'store/cart.html', {
        'items': items,
        'subtotal': subtotal,
        'shipping': shipping,
        'total': subtotal + shipping,
    })


@login_required
@require_POST
def cart_add(request, product_id):
    product = get_object_or_404(
        Product,
        pk=product_id,
        is_available=True
    )

    if product.stock < 1:
        messages.error(request, 'This product is currently out of stock.')
        return redirect('product_detail', product_id=product.id)

    item, created = CartItem.objects.get_or_create(
        user=request.user,
        product=product,
        defaults={'quantity': 1}
    )

    if not created and item.quantity < product.stock:
        item.quantity += 1
        item.save(update_fields=['quantity'])

    messages.success(request, f'{product.name} added to your bag.')
    return redirect('cart')


@login_required
@require_POST
def cart_update(request, item_id):
    item = get_object_or_404(
        CartItem,
        pk=item_id,
        user=request.user
    )

    try:
        quantity = int(request.POST.get('quantity', 1))
    except (TypeError, ValueError):
        quantity = 1

    if quantity <= 0:
        item.delete()

    elif quantity <= item.product.stock:
        item.quantity = quantity
        item.save(update_fields=['quantity'])

    else:
        messages.error(
            request,
            f'Only {item.product.stock} item(s) are available.'
        )

    return redirect('cart')


@login_required
@require_POST
def cart_remove(request, item_id):
    get_object_or_404(
        CartItem,
        pk=item_id,
        user=request.user
    ).delete()

    return redirect('cart')


@login_required
def wishlist_view(request):
    items = WishlistItem.objects.filter(
        user=request.user
    ).select_related('product')

    return render(request, 'store/wishlist.html', {
        'items': items,
    })


@login_required
@require_POST
def wishlist_toggle(request, product_id):
    product = get_object_or_404(
        Product,
        pk=product_id,
        is_available=True
    )

    item = WishlistItem.objects.filter(
        user=request.user,
        product=product
    ).first()

    if item:
        item.delete()
        messages.info(request, 'Removed from your wishlist.')
    else:
        WishlistItem.objects.create(
            user=request.user,
            product=product
        )
        messages.success(request, 'Added to your wishlist.')

    return redirect(request.POST.get('next') or 'wishlist')


@login_required
def checkout(request):
    cart_items = list(
        CartItem.objects.filter(
            user=request.user
        ).select_related('product')
    )

    if not cart_items:
        messages.info(request, 'Your shopping bag is empty.')
        return redirect('shop')

    subtotal = sum(
        (item.line_total for item in cart_items),
        Decimal('0.00')
    )

    shipping = (
        Decimal('0.00')
        if subtotal >= Decimal('1999.00')
        else Decimal('99.00')
    )

    if request.method == 'POST':
        required = [
            'full_name',
            'email',
            'phone',
            'address',
            'city',
            'state',
            'postal_code',
        ]

        data = {
            key: request.POST.get(key, '').strip()
            for key in required
        }

        if not all(data.values()):
            messages.error(
                request,
                'Please complete every delivery address field.'
            )

        elif any(
            item.quantity > item.product.stock
            for item in cart_items
        ):
            messages.error(
                request,
                'One or more products no longer have the requested stock. Please update your bag.'
            )
            return redirect('cart')

        else:
            payment = request.POST.get('payment_method', 'COD')

            if payment not in dict(Order.PAYMENT_CHOICES):
                payment = 'COD'

            with transaction.atomic():
                order = Order.objects.create(
                    user=request.user,
                    **data,
                    payment_method=payment,
                    payment_status=(
                        'Demo - Not Charged'
                        if payment == 'ONLINE_DEMO'
                        else 'Pay on Delivery'
                    ),
                    subtotal=subtotal,
                    shipping=shipping,
                    total=subtotal + shipping,
                )

                for item in cart_items:
                    product = Product.objects.select_for_update().get(
                        pk=item.product_id
                    )

                    if item.quantity > product.stock:
                        transaction.set_rollback(True)
                        messages.error(
                            request,
                            f'Insufficient stock for {product.name}.'
                        )
                        return redirect('cart')

                    OrderItem.objects.create(
                        order=order,
                        product=product,
                        product_name=product.name,
                        unit_price=product.price,
                        quantity=item.quantity,
                    )

                    product.stock -= item.quantity
                    product.save(update_fields=['stock'])

                CartItem.objects.filter(user=request.user).delete()

            return redirect('order_success', order_id=order.id)

    return render(request, 'store/checkout.html', {
        'items': cart_items,
        'subtotal': subtotal,
        'shipping': shipping,
        'total': subtotal + shipping,
    })


@login_required
def order_success(request, order_id):
    order = get_object_or_404(
        Order,
        pk=order_id,
        user=request.user
    )

    return render(request, 'store/order_success.html', {
        'order': order,
    })


@login_required
def orders(request):
    order_list = Order.objects.filter(
        user=request.user
    ).order_by('-created_at')

    return render(request, 'store/orders.html', {
        'orders': order_list,
    })
