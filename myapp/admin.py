from django.contrib import admin
from .models import Product, Order, OrderItem

# Register your models here.



@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "price", "size", "stock", "created")
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name", "description")

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ("price",)

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "full_name", "email", "created", "paid")
    inlines = [OrderItemInline]
