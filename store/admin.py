
from django.contrib import admin

from .models import (
    Category,
    CartItem,
    Order,
    OrderItem,
    OrderRequest,
    Product,
    WishlistItem,
)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'is_active', 'created_at')
    list_filter = ('is_active',)
    search_fields = ('name', 'slug', 'description')
    prepopulated_fields = {'slug': ('name',)}
    readonly_fields = ('created_at',)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        'name',
        'category',
        'product_type',
        'material',
        'price',
        'estimated_delivery_days',
        'available_sizes',
        'stock',
        'is_available',
    )

    list_filter = (
        'category',
        'product_type',
        'material',
        'is_available',
    )

    search_fields = ('name', 'description')

    list_editable = (
        'product_type',
        'material',
        'price',
        'estimated_delivery_days',
        'stock',
        'is_available',
    )

    fieldsets = (
        ('Product Information', {
            'fields': (
                'name',
                'category',
                'product_type',
                'description',
                'price',
            )
        }),
        ('Product Images', {
            'fields': (
                'image_url',
                'image_path',
            )
        }),
        ('Material & Delivery', {
            'fields': (
                'material',
                'estimated_delivery_days',
            ),
            'description': 'Select the product material and enter its estimated delivery time in days.'
        }),
        ('Size & Stock', {
            'fields': (
                'available_sizes',
                'stock',
                'is_available',
            ),
            'description': 'Enter sizes separated by commas. Example: XS, S, M, L, XL, XXL'
        }),
    )


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = (
        'product',
        'product_name',
        'unit_price',
        'size',
        'quantity',
    )


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        'order_number',
        'full_name',
        'user',
        'total',
        'status',
        'payment_method',
        'created_at',
        'delivered_at',
    )

    list_filter = ('status', 'payment_method', 'created_at')
    search_fields = ('order_number', 'full_name', 'email', 'phone')
    list_editable = ('status',)
    inlines = [OrderItemInline]

    readonly_fields = (
        'order_number',
        'user',
        'subtotal',
        'shipping',
        'total',
        'created_at',
        'delivered_at',
    )


@admin.register(OrderRequest)
class OrderRequestAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'order',
        'user',
        'request_type',
        'status',
        'tracking_status',
        'created_at',
        'reviewed_at',
    )

    list_filter = (
        'request_type',
        'status',
        'tracking_status',
        'created_at',
    )

    search_fields = (
        'order__order_number',
        'user__username',
        'user__email',
        'reason',
    )

    list_editable = (
        'status',
        'tracking_status',
    )

    readonly_fields = (
        'user',
        'order',
        'order_item',
        'request_type',
        'reason',
        'requested_size',
        'created_at',
        'updated_at',
        'reviewed_at',
    )

    fieldsets = (
        ('Customer Request', {
            'fields': (
                'user',
                'order',
                'order_item',
                'request_type',
                'reason',
                'requested_size',
                'created_at',
            )
        }),
        ('Admin Review & Tracking', {
            'fields': (
                'status',
                'tracking_status',
                'admin_response',
                'reviewed_at',
                'updated_at',
            )
        }),
    )

    actions = (
        'approve_requests',
        'reject_requests',
        'complete_requests',
    )

    @admin.action(description='Approve selected requests')
    def approve_requests(self, request, queryset):
        for order_request in queryset:
            order_request.status = 'APPROVED'
            order_request.save()

    @admin.action(description='Reject selected requests')
    def reject_requests(self, request, queryset):
        for order_request in queryset:
            order_request.status = 'REJECTED'
            order_request.save()

    @admin.action(description='Mark selected requests completed')
    def complete_requests(self, request, queryset):
        for order_request in queryset:
            order_request.status = 'COMPLETED'
            order_request.save()


@admin.register(CartItem)
class CartItemAdmin(admin.ModelAdmin):
    list_display = ('user', 'product', 'size', 'quantity', 'added_at')
    search_fields = ('user__username', 'product__name')


@admin.register(WishlistItem)
class WishlistItemAdmin(admin.ModelAdmin):
    list_display = ('user', 'product', 'added_at')
    search_fields = ('user__username', 'product__name')
