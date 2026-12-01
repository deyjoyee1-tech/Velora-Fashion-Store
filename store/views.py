
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import (
    authenticate,
    login,
    logout,
    update_session_auth_hash,
    get_user_model,
)
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm, PasswordChangeForm
from django.db import transaction
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .models import (
    Category,
    CartItem,
    CustomerProfile,
    Order,
    OrderItem,
    OrderRequest,
    Product,
    WishlistItem,
)


def home(request):
    products = Product.objects.filter(
        is_available=True,
        category__is_active=True
    ).select_related('category').order_by('-created_at')[:8]

    categories = Category.objects.filter(is_active=True)

    wishlist_product_ids = set()
    if request.user.is_authenticated:
        wishlist_product_ids = set(
            WishlistItem.objects.filter(
                user=request.user
            ).values_list('product_id', flat=True)
        )

    return render(request, 'store/index.html', {
        'products': products,
        'categories': categories,
        'wishlist_product_ids': wishlist_product_ids,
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

    wishlist_product_ids = set()
    if request.user.is_authenticated:
        wishlist_product_ids = set(
            WishlistItem.objects.filter(
                user=request.user
            ).values_list('product_id', flat=True)
        )

    return render(request, 'store/shop.html', {
        'products': products.order_by('-created_at'),
        'categories': categories,
        'category': category,
        'category_name': selected_category.name if selected_category else 'All Collections',
        'search': search,
        'wishlist_product_ids': wishlist_product_ids,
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
def profile_view(request):
    user = request.user
    password_form = PasswordChangeForm(user)

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'update_profile':
            first_name = request.POST.get('first_name', '').strip()
            last_name = request.POST.get('last_name', '').strip()
            email = request.POST.get('email', '').strip()

            if not email:
                messages.error(request, 'Email address cannot be empty.')

            elif get_user_model().objects.filter(
                email__iexact=email
            ).exclude(pk=user.pk).exists():
                messages.error(request, 'This email address is already in use.')

            else:
                user.first_name = first_name
                user.last_name = last_name
                user.email = email
                user.save()

                messages.success(request, 'Your profile has been updated.')
                return redirect('profile')

        elif action == 'change_password':
            password_form = PasswordChangeForm(user, request.POST)

            if password_form.is_valid():
                updated_user = password_form.save()
                update_session_auth_hash(request, updated_user)
                messages.success(
                    request,
                    'Your password has been changed successfully.'
                )
                return redirect('profile')

            messages.error(request, 'Please correct the password form errors.')

    return render(request, 'store/profile.html', {
        'user': user,
        'password_form': password_form,
    })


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

    size_options = product.size_options
    selected_size = request.POST.get('size', '').strip()

    if size_options and selected_size not in size_options:
        messages.error(request, 'Please select a valid size before adding this product.')
        return redirect('product_detail', product_id=product.id)

    if not size_options:
        selected_size = ''

    existing_quantity = CartItem.objects.filter(
        user=request.user,
        product=product
    ).aggregate(total=Sum('quantity'))['total'] or 0

    if existing_quantity >= product.stock:
        messages.error(
            request,
            f'Only {product.stock} item(s) are available in total.'
        )
        return redirect('cart')

    item, created = CartItem.objects.get_or_create(
        user=request.user,
        product=product,
        size=selected_size,
        defaults={'quantity': 1}
    )

    if not created:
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

    else:
        other_quantity = CartItem.objects.filter(
            user=request.user,
            product=item.product
        ).exclude(pk=item.pk).aggregate(
            total=Sum('quantity')
        )['total'] or 0

        if other_quantity + quantity <= item.product.stock:
            item.quantity = quantity
            item.save(update_fields=['quantity'])
            messages.success(request, 'Your bag has been updated.')

        else:
            messages.error(
                request,
                f'Only {item.product.stock - other_quantity} more item(s) can be selected for this product.'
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

    messages.success(request, 'Item removed from your bag.')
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

        else:
            payment = request.POST.get('payment_method', 'COD')

            if payment not in dict(Order.PAYMENT_CHOICES):
                payment = 'COD'

            order_error = None

            with transaction.atomic():
                locked_products = {}
                product_totals = {}

                for item in cart_items:
                    product = locked_products.get(item.product_id)

                    if product is None:
                        product = Product.objects.select_for_update().get(
                            pk=item.product_id
                        )
                        locked_products[item.product_id] = product

                    product_totals[item.product_id] = (
                        product_totals.get(item.product_id, 0)
                        + item.quantity
                    )

                    if not product.is_available:
                        order_error = f'{product.name} is no longer available.'
                        break

                    if product.size_options and item.size not in product.size_options:
                        order_error = (
                            f'The selected size for {product.name} is no longer available. '
                            'Please remove it from your bag and select another size.'
                        )
                        break

                    if not product.size_options and item.size:
                        order_error = (
                            f'The size options for {product.name} have changed. '
                            'Please remove it from your bag and add it again.'
                        )
                        break

                if not order_error:
                    for product_id, quantity in product_totals.items():
                        product = locked_products[product_id]

                        if quantity > product.stock:
                            order_error = (
                                f'Only {product.stock} item(s) of {product.name} are available.'
                            )
                            break

                if not order_error:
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
                        product = locked_products[item.product_id]

                        OrderItem.objects.create(
                            order=order,
                            product=product,
                            product_name=product.name,
                            unit_price=product.price,
                            size=item.size,
                            quantity=item.quantity,
                        )

                    for product_id, quantity in product_totals.items():
                        product = locked_products[product_id]
                        product.stock -= quantity
                        product.save(update_fields=['stock'])

                    CartItem.objects.filter(user=request.user).delete()

            if order_error:
                messages.error(request, order_error)
                return redirect('cart')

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
    order_list = (
        Order.objects.filter(user=request.user)
        .prefetch_related('items__product', 'requests')
        .order_by('-created_at')
    )

    for order in order_list:
        all_requests = order.requests.all().order_by('-created_at')

        display_requests = []
        cancellation_added = False

        for order_request in all_requests:
            if order_request.request_type == 'CANCEL':
                if cancellation_added:
                    continue

                cancellation_added = True

            display_requests.append(order_request)

        order.display_requests = display_requests

    return render(request, 'store/orders.html', {
        'orders': order_list,
    })


@login_required
@require_POST
def submit_order_request(request, order_id):
    order = get_object_or_404(
        Order,
        pk=order_id,
        user=request.user
    )

    request_type = request.POST.get('request_type', '').strip().upper()
    reason = request.POST.get('reason', '').strip()
    requested_size = request.POST.get('requested_size', '').strip()

    if request_type not in ['CANCEL', 'RETURN', 'EXCHANGE']:
        messages.error(request, 'Invalid request type.')
        return redirect('orders')

    if not reason:
        messages.error(request, 'Please provide a reason for your request.')
        return redirect('orders')

    order_item = None

    if request_type == 'CANCEL':
        if not order.can_request_cancellation:
            messages.error(
                request,
                'This order can no longer be cancelled.'
            )
            return redirect('orders')

    else:
        if not order.is_return_exchange_eligible:
            messages.error(
                request,
                'Returns and exchanges are available only within 14 days of delivery.'
            )
            return redirect('orders')

        item_id = request.POST.get('order_item_id', '').strip()

        if not item_id:
            messages.error(request, 'Please select a product.')
            return redirect('orders')

        order_item = get_object_or_404(
            OrderItem,
            pk=item_id,
            order=order
        )

        if request_type == 'EXCHANGE':
            available_sizes = (
                order_item.product.size_options
                if order_item.product
                else []
            )

            if not requested_size:
                messages.error(
                    request,
                    'Please select the size you want.'
                )
                return redirect('orders')

            if requested_size not in available_sizes:
                messages.error(
                    request,
                    'Please select a valid available size.'
                )
                return redirect('orders')

            if requested_size == order_item.size:
                messages.error(
                    request,
                    'Please select a different size for your exchange.'
                )
                return redirect('orders')

        else:
            requested_size = ''

    existing_request = OrderRequest.objects.filter(
        order=order,
        order_item=order_item,
        request_type=request_type,
        status__in=['PENDING', 'APPROVED']
    ).exists()

    if existing_request:
        messages.warning(
            request,
            'A request for this order or product is already being processed.'
        )
        return redirect('orders')

    OrderRequest.objects.create(
        user=request.user,
        order=order,
        order_item=order_item,
        request_type=request_type,
        reason=reason,
        requested_size=requested_size,
        status='PENDING'
    )

    messages.success(
        request,
        'Your request has been submitted. You can track its status in My Orders.'
    )

    return redirect('orders')