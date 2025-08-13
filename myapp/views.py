from django.shortcuts import render
from decimal import Decimal
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from .models import Product, Order, OrderItem
from .forms import ProductForm, CheckoutForm

# ---------- Helpers ----------
def _get_cart(session):
    cart = session.get("cart")
    if cart is None:
        cart = {}
        session["cart"] = cart
    return cart

def _cart_items(cart):
    items = []
    for pid, qty in cart.items():
        try:
            product = Product.objects.get(pk=int(pid))  # convert key to int
            subtotal = product.price * qty
            items.append({
                "product": product,
                "quantity": qty,
                "subtotal": subtotal
            })
        except Product.DoesNotExist:
            continue
    return items

# ---------- Store ----------
def product_list(request):
    q = request.GET.get("q", "")
    products = Product.objects.all()
    if q:
        products = products.filter(name__icontains=q)
    return render(request, "myapp/product_list.html", {"products": products, "q": q})

def product_detail(request, slug):
    product = get_object_or_404(Product, slug=slug)
    return render(request, "myapp/product_detail.html", {"product": product})

# ---------- CRUD ----------
def product_create(request):
    if request.method == "POST":
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, "Product created.")
            return redirect("myapp:product_list")
    else:
        form = ProductForm()
    return render(request, "myapp/product_form.html", {"form": form, "title": "Create Product"})

def product_update(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == "POST":
        form = ProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            form.save()
            messages.success(request, "Product updated.")
            return redirect("myapp:product_list")
    else:
        form = ProductForm(instance=product)
    return render(request, "myapp/product_form.html", {"form": form, "title": "Edit Product"})

def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == "POST":
        product.delete()
        messages.success(request, "Product deleted.")
        return redirect("myapp:product_list")
    return render(request, "myapp/product_confirm_delete.html", {"product": product})

# ---------- Cart ----------
def add_to_cart(request, product_id):
    product = get_object_or_404(Product, pk=product_id)
    qty = int(request.GET.get("qty", 1))
    cart = _get_cart(request.session)

    pid = str(product.id)  # store as string
    cart[pid] = cart.get(pid, 0) + max(1, qty)

    request.session.modified = True
    messages.success(request, f"Added {product.name} to cart.")
    return redirect("myapp:cart_detail")

def remove_from_cart(request, product_id):
    cart = _get_cart(request.session)
    pid = str(product_id)  # match stored string key
    cart.pop(pid, None)
    request.session.modified = True
    messages.info(request, "Item removed from cart.")
    return redirect("myapp:cart_detail")

def clear_cart(request):
    request.session["cart"] = {}
    request.session.modified = True
    messages.info(request, "Cart cleared.")
    return redirect("myapp:cart_detail")

def cart_detail(request):
    cart = _get_cart(request.session)
    items = _cart_items(cart)
    total = sum(i["subtotal"] for i in items) if items else Decimal("0.00")
    return render(request, "myapp/cart.html", {"items": items, "total": total})

# ---------- Checkout ----------
def checkout(request):
    cart = _get_cart(request.session)
    if not cart:
        messages.warning(request, "Your cart is empty.")
        return redirect("myapp:product_list")

    items = _cart_items(cart)
    total = sum(i["subtotal"] for i in items)

    if request.method == "POST":
        form = CheckoutForm(request.POST)
        if form.is_valid():
            order = form.save()
            for it in items:
                OrderItem.objects.create(
                    order=order,
                    product=it["product"],
                    price=it["product"].price,
                    quantity=it["quantity"],
                )
                it["product"].stock = max(0, it["product"].stock - it["quantity"])
                it["product"].save()
            request.session["cart"] = {}
            request.session.modified = True
            messages.success(request, "Order placed successfully.")
            return redirect("myapp:order_success", order_id=order.id)
    else:
        form = CheckoutForm()

    return render(request, "myapp/checkout.html", {"form": form, "items": items, "total": total})

def order_success(request, order_id):
    order = get_object_or_404(Order, pk=order_id)
    return render(request, "myapp/order_success.html", {"order": order})
