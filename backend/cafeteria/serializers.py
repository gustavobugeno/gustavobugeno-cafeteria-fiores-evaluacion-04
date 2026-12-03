from datetime import time, timedelta

from django.db import transaction
from django.utils import timezone
from rest_framework import serializers

from .models import Category, Order, OrderItem, Product, User


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "description"]


class ProductSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)

    class Meta:
        model = Product
        fields = [
            "id", "category", "category_name", "name", "code", "description",
            "price", "stock", "available",
        ]
        read_only_fields = ["code"]

    @transaction.atomic
    def create(self, validated_data):
        list(Category.objects.select_for_update().order_by("pk").values_list("pk", flat=True))
        used_codes = set(Product.objects.values_list("code", flat=True))
        code = next(
            (f"CAF-{number:03d}" for number in range(1, 1000) if f"CAF-{number:03d}" not in used_codes),
            None,
        )
        if code is None:
            raise serializers.ValidationError({"code": "No quedan códigos de producto disponibles."})
        validated_data["code"] = code
        return super().create(validated_data)

    def validate_price(self, value):
        if value < 100 or value > 20000:
            raise serializers.ValidationError("El precio debe estar entre $100 y $20.000.")
        return value

    def validate_stock(self, value):
        if value < 0:
            raise serializers.ValidationError("El stock no puede ser negativo.")
        return value

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "first_name", "last_name", "email", "role"]


class OrderItemInputSerializer(serializers.Serializer):
    product = serializers.IntegerField(min_value=1)
    quantity = serializers.IntegerField(min_value=1, max_value=10)


class OrderCreateSerializer(serializers.Serializer):
    pickup_at = serializers.DateTimeField()
    observation = serializers.CharField(required=False, allow_blank=True, max_length=500)
    items = OrderItemInputSerializer(many=True, allow_empty=False)

    def validate_pickup_at(self, value):
        local_pickup = timezone.localtime(value)
        if not time(8, 0) <= local_pickup.time().replace(tzinfo=None) <= time(18, 0):
            raise serializers.ValidationError("La hora de retiro debe estar entre 08:00 y 18:00.")
        if value < timezone.now() + timedelta(minutes=20):
            raise serializers.ValidationError("El retiro debe solicitarse con al menos 20 minutos de anticipación.")
        return value

    def validate_items(self, items):
        if sum(item["quantity"] for item in items) > 10:
            raise serializers.ValidationError("No se permiten más de 10 unidades por pedido.")
        totals = {}
        for item in items:
            totals[item["product"]] = totals.get(item["product"], 0) + item["quantity"]
        if any(quantity > 10 for quantity in totals.values()):
            raise serializers.ValidationError("No se permiten más de 10 unidades del mismo producto.")
        return [{"product": product_id, "quantity": quantity} for product_id, quantity in totals.items()]

    def create(self, validated_data):
        from .services import create_order

        return create_order(
            customer=self.context["request"].user,
            pickup_at=validated_data["pickup_at"],
            observation=validated_data.get("observation", ""),
            items=validated_data["items"],
        )


class OrderItemSerializer(serializers.ModelSerializer):
    subtotal = serializers.IntegerField(read_only=True)

    class Meta:
        model = OrderItem
        fields = ["id", "product", "product_name", "product_code", "quantity", "unit_price", "subtotal"]


class OrderSerializer(serializers.ModelSerializer):
    customer_username = serializers.CharField(source="customer.username", read_only=True)
    items = OrderItemSerializer(many=True, read_only=True)
    status_label = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = Order
        fields = [
            "id", "customer", "customer_username", "pickup_at", "observation",
            "status", "status_label", "total", "created_at", "items",
        ]
