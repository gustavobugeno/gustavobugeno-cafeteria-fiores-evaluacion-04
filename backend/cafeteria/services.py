from django.core.exceptions import ValidationError
from django.db import transaction
from rest_framework.exceptions import ValidationError as APIValidationError

from .models import Order, OrderItem, Product


@transaction.atomic
def create_order(customer, pickup_at, observation, items):
    products = {
        product.pk: product
        for product in Product.objects.select_for_update().filter(
            pk__in=[item["product"] for item in items]
        )
    }
    errors = {}
    for item in items:
        product = products.get(item["product"])
        if product is None:
            errors.setdefault("items", []).append(f"El producto {item['product']} no existe.")
        elif not product.available:
            errors.setdefault("items", []).append(f"{product.name} no está disponible.")
        elif product.stock < item["quantity"]:
            errors.setdefault("items", []).append(f"Stock insuficiente para {product.name}.")
    if errors:
        raise APIValidationError(errors)

    total = sum(products[item["product"]].price * item["quantity"] for item in items)
    order = Order.objects.create(
        customer=customer, pickup_at=pickup_at, observation=observation, total=total
    )
    order_items = []
    for item in items:
        product = products[item["product"]]
        order_items.append(
            OrderItem(
                order=order,
                product=product,
                product_name=product.name,
                product_code=product.code,
                quantity=item["quantity"],
                unit_price=product.price,
            )
        )
        product.stock -= item["quantity"]
        product.save(update_fields=["stock"])
    OrderItem.objects.bulk_create(order_items)
    return order


@transaction.atomic
def cancel_order(order):
    order = Order.objects.select_for_update().get(pk=order.pk)
    if order.status != Order.Status.PENDIENTE:
        raise APIValidationError({"status": "Solo se pueden cancelar pedidos pendientes."})
    for item in order.items.select_related("product").all():
        product = Product.objects.select_for_update().get(pk=item.product_id)
        product.stock += item.quantity
        product.save(update_fields=["stock"])
    order.status = Order.Status.CANCELADO
    order.save(update_fields=["status"])
    return order


def transition_order(order, next_status):
    sequence = [
        Order.Status.PENDIENTE,
        Order.Status.EN_PREPARACION,
        Order.Status.LISTO,
        Order.Status.ENTREGADO,
    ]
    try:
        expected = sequence[sequence.index(order.status) + 1]
    except (ValueError, IndexError):
        raise APIValidationError({"status": "Este pedido no puede avanzar a otro estado."})
    if next_status != expected:
        raise APIValidationError({"status": f"El siguiente estado permitido es {expected}."})
    order.status = next_status
    order.save(update_fields=["status"])
    return order
