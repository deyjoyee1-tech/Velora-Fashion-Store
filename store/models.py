
from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.text import slugify


class Category(models.Model):
    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=120, unique=True, blank=True)
    description = models.TextField(blank=True)
    image_url = models.URLField(max_length=500, blank=True)
    image_path = models.CharField(
        max_length=255,
        blank=True,
        help_text="Path inside static/, e.g. images/category.jpg"
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name)
            new_slug = base_slug
            counter = 2

            while Category.objects.filter(
                slug=new_slug
            ).exclude(pk=self.pk).exists():
                new_slug = f"{base_slug}-{counter}"
                counter += 1

            self.slug = new_slug

        super().save(*args, **kwargs)

    @property
    def display_image(self):
        if self.image_url:
            return self.image_url

        if self.image_path:
            from django.templatetags.static import static
            return static(self.image_path)

        return ''

    def __str__(self):
        return self.name

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'Categories'


class Product(models.Model):

    PRODUCT_TYPE_CHOICES = [
        ('T_SHIRT', 'T-Shirt'),
        ('SHIRT', 'Shirt'),
        ('DRESS', 'Dress'),
        ('TOP', 'Top'),
        ('KURTA', 'Kurta'),
        ('SAREE', 'Saree'),
        ('JEANS', 'Jeans'),
        ('TROUSERS', 'Trousers'),
        ('SKIRT', 'Skirt'),
        ('SHORTS', 'Shorts'),
        ('OTHER', 'Other'),
    ]

    MATERIAL_CHOICES = [
        ('COTTON', 'Cotton'),
        ('LINEN', 'Linen'),
        ('SILK', 'Silk'),
        ('DENIM', 'Denim'),
        ('POLYESTER', 'Polyester'),
        ('RAYON', 'Rayon'),
        ('WOOL', 'Wool'),
        ('OTHER', 'Other'),
    ]

    name = models.CharField(max_length=200)

    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name='products'
    )

    product_type = models.CharField(
        max_length=20,
        choices=PRODUCT_TYPE_CHOICES,
        blank=True,
        default='',
        db_index=True,
        help_text="Select the clothing type, e.g. Dress, Shirt, T-Shirt."
    )

    material = models.CharField(
        max_length=20,
        choices=MATERIAL_CHOICES,
        blank=True,
        default='',
        db_index=True
    )

    estimated_delivery_days = models.PositiveSmallIntegerField(
        default=5,
        help_text="Estimated delivery time in days."
    )

    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)

    image_url = models.URLField(max_length=500, blank=True)

    image_path = models.CharField(
        max_length=255,
        blank=True,
        help_text="Path inside static/, e.g. images/shirt1.jpg"
    )

    available_sizes = models.CharField(
        max_length=200,
        blank=True,
        default='',
        help_text="Enter comma-separated sizes, e.g. XS, S, M, L, XL, XXL"
    )

    stock = models.PositiveIntegerField(default=0)
    is_available = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    @property
    def display_image(self):
        if self.image_url:
            return self.image_url

        if self.image_path:
            from django.templatetags.static import static
            return static(self.image_path)

        return ''

    @property
    def size_options(self):
        return [
            size.strip()
            for size in self.available_sizes.split(',')
            if size.strip()
        ]


class CartItem(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='velora_cart_items'
    )
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    size = models.CharField(max_length=20, blank=True, default='')
    quantity = models.PositiveIntegerField(default=1)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'product', 'size'],
                name='unique_user_cart_product_size'
            )
        ]
        ordering = ['-added_at']

    @property
    def line_total(self):
        return self.product.price * self.quantity


class WishlistItem(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='velora_wishlist_items'
    )
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'product'],
                name='unique_user_wishlist_product'
            )
        ]
        ordering = ['-added_at']


class Order(models.Model):

    STATUS_CHOICES = [
        ('PLACED', 'Order Placed'),
        ('PROCESSING', 'Processing'),
        ('SHIPPED', 'Shipped'),
        ('DELIVERED', 'Delivered'),
        ('CANCELLED', 'Cancelled'),
    ]

    PAYMENT_CHOICES = [
        ('COD', 'Cash on Delivery'),
        ('RAZORPAY', 'Razorpay Online Payment'),
        ('ONLINE_DEMO', 'Online Payment (Demo - Legacy)'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='velora_orders'
    )
    order_number = models.CharField(max_length=24, unique=True, blank=True)
    full_name = models.CharField(max_length=150)
    email = models.EmailField()
    phone = models.CharField(max_length=20)
    address = models.TextField()
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=12)

    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_CHOICES,
        default='COD'
    )

    payment_status = models.CharField(max_length=30, default='Pending')

    razorpay_order_id = models.CharField(
        max_length=100,
        blank=True,
        default=''
    )

    razorpay_payment_id = models.CharField(
        max_length=100,
        blank=True,
        default=''
    )

    razorpay_signature = models.CharField(
        max_length=255,
        blank=True,
        default=''
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='PLACED'
    )

    subtotal = models.DecimalField(max_digits=10, decimal_places=2)
    shipping = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(default=timezone.now)

    delivered_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Automatically recorded when the order is marked Delivered."
    )

    def save(self, *args, **kwargs):
        if not self.order_number:
            from uuid import uuid4
            self.order_number = 'VEL' + uuid4().hex[:10].upper()

        if self.status == 'DELIVERED' and not self.delivered_at:
            self.delivered_at = timezone.now()

            if kwargs.get('update_fields') is not None:
                kwargs['update_fields'] = set(kwargs['update_fields'])
                kwargs['update_fields'].add('delivered_at')

        super().save(*args, **kwargs)

    @property
    def return_exchange_deadline(self):
        if not self.delivered_at:
            return None

        return self.delivered_at + timedelta(days=14)

    @property
    def is_return_exchange_eligible(self):
        if self.status != 'DELIVERED' or not self.delivered_at:
            return False

        return timezone.now() <= self.return_exchange_deadline

    @property
    def days_left_for_return(self):
        if not self.is_return_exchange_eligible:
            return 0

        remaining = self.return_exchange_deadline - timezone.now()
        return max(0, remaining.days + (remaining.seconds > 0))

    @property
    def can_request_cancellation(self):
        return self.status in ('PLACED', 'PROCESSING')

    def __str__(self):
        return self.order_number


class OrderItem(models.Model):
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name='items'
    )
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    product_name = models.CharField(max_length=200)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    size = models.CharField(max_length=20, blank=True, default='')
    quantity = models.PositiveIntegerField()

    @property
    def line_total(self):
        return self.unit_price * self.quantity


class OrderRequest(models.Model):

    REQUEST_TYPE_CHOICES = [
        ('CANCEL', 'Cancellation'),
        ('RETURN', 'Return'),
        ('EXCHANGE', 'Exchange'),
    ]

    STATUS_CHOICES = [
        ('PENDING', 'Pending Review'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
        ('COMPLETED', 'Completed'),
    ]

    TRACKING_CHOICES = [
        ('SUBMITTED', 'Request Submitted'),
        ('UNDER_REVIEW', 'Under Admin Review'),
        ('CANCEL_APPROVED', 'Cancellation Approved'),
        ('CANCELLATION_PROCESSING', 'Cancellation Processing'),
        ('CANCELLATION_COMPLETED', 'Cancellation Completed'),
        ('RETURN_APPROVED', 'Return Approved'),
        ('PICKUP_SCHEDULED', 'Pickup Scheduled'),
        ('ITEM_RECEIVED', 'Item Received'),
        ('REFUND_PROCESSING', 'Refund Processing'),
        ('REFUNDED', 'Refund Completed'),
        ('EXCHANGE_APPROVED', 'Exchange Approved'),
        ('REPLACEMENT_SHIPPED', 'Replacement Shipped'),
        ('EXCHANGE_COMPLETED', 'Exchange Completed'),
        ('REJECTED', 'Request Rejected'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='velora_order_requests'
    )

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name='requests'
    )

    order_item = models.ForeignKey(
        OrderItem,
        on_delete=models.CASCADE,
        related_name='requests',
        null=True,
        blank=True,
        help_text="Select an item for a return or exchange. Leave blank for full order cancellation."
    )

    request_type = models.CharField(
        max_length=12,
        choices=REQUEST_TYPE_CHOICES
    )

    reason = models.TextField(
        help_text="Customer must explain why they are requesting this."
    )

    requested_size = models.CharField(
        max_length=20,
        blank=True,
        help_text="Replacement size for an exchange."
    )

    status = models.CharField(
        max_length=12,
        choices=STATUS_CHOICES,
        default='PENDING'
    )

    tracking_status = models.CharField(
        max_length=30,
        choices=TRACKING_CHOICES,
        default='SUBMITTED'
    )

    admin_response = models.TextField(
        blank=True,
        help_text="Admin's response to the customer."
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    def save(self, *args, **kwargs):
        if self.pk:
            previous_status = (
                OrderRequest.objects
                .filter(pk=self.pk)
                .values_list('status', flat=True)
                .first()
            )

        if self.status in ('APPROVED', 'REJECTED', 'COMPLETED'):
            if not self.reviewed_at:
                self.reviewed_at = timezone.now()

        if self.status == 'APPROVED':

            if self.request_type == 'CANCEL':
                if self.tracking_status in ('SUBMITTED', 'UNDER_REVIEW'):
                    self.tracking_status = 'CANCEL_APPROVED'

            elif self.request_type == 'RETURN':
                if self.tracking_status in ('SUBMITTED', 'UNDER_REVIEW'):
                    self.tracking_status = 'RETURN_APPROVED'

            elif self.request_type == 'EXCHANGE':
                if self.tracking_status in ('SUBMITTED', 'UNDER_REVIEW'):
                    self.tracking_status = 'EXCHANGE_APPROVED'

        elif self.status == 'REJECTED':
            self.tracking_status = 'REJECTED'

        update_fields = kwargs.get('update_fields')

        if update_fields is not None:
            update_fields = set(update_fields)
            update_fields.add('tracking_status')

            if self.reviewed_at:
                update_fields.add('reviewed_at')

            kwargs['update_fields'] = update_fields

        super().save(*args, **kwargs)

        if (
            self.status == 'APPROVED'
            and self.request_type == 'CANCEL'
        ):
            if self.order.status != 'CANCELLED':
                self.order.status = 'CANCELLED'
                self.order.save(update_fields=['status'])

    def __str__(self):
        return f"{self.get_request_type_display()} - {self.order.order_number}"

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Order Request'
        verbose_name_plural = 'Order Requests'


class CustomerProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='velora_profile'
    )
    phone_number = models.CharField(max_length=20, blank=True)
    area = models.CharField(max_length=120, blank=True)
    phone_verified = models.BooleanField(default=False)
    phone_verified_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username}'s VÊLORA profile"


class PasswordResetVerification(models.Model):

    CHANNEL_CHOICES = [
        ('EMAIL', 'Email'),
        ('SMS', 'SMS'),
        ('VOICE', 'Voice Call'),
        ('WHATSAPP', 'WhatsApp'),
    ]

    PURPOSE_CHOICES = [
        ('PASSWORD_RESET', 'Password Reset'),
        ('PHONE_VERIFY', 'Phone Verification'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='velora_verifications'
    )

    channel = models.CharField(
        max_length=12,
        choices=CHANNEL_CHOICES
    )

    purpose = models.CharField(
        max_length=20,
        choices=PURPOSE_CHOICES
    )

    destination = models.CharField(max_length=255)
    code_hash = models.CharField(max_length=128, blank=True)
    provider_reference = models.CharField(max_length=255, blank=True)
    expires_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)
    is_used = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'purpose', 'created_at']),
        ]

    @property
    def is_expired(self):
        return timezone.now() >= self.expires_at

    def __str__(self):
        return f"{self.user.username} - {self.get_purpose_display()}"
