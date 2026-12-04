import re

from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, RegexValidator
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        CLIENTE = "cliente", "Cliente"
        ENCARGADO = "encargado", "Encargado"
        BARISTA = "barista", "Barista"

    role = models.CharField(max_length=12, choices=Role.choices, default=Role.CLIENTE)


class Category(models.Model):
    name = models.CharField(max_length=80, unique=True)
    description = models.CharField(max_length=240, blank=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "categorías"

    def __str__(self):
        return self.name


class Product(models.Model):
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="products")
    name = models.CharField(max_length=120)
    code = models.CharField(
        max_length=7,
        unique=True,
        validators=[RegexValidator(r"^CAF-\d{3}$", "El código debe tener formato CAF-000.")],
    )
    description = models.CharField(max_length=300, blank=True)
    price = models.PositiveIntegerField(validators=[MinValueValidator(100)])
    stock = models.PositiveIntegerField()
    available = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def clean(self):
        super().clean()
        if self.price > 20000:
            raise ValidationError({"price": "El precio máximo permitido es $20.000."})
        if self.stock is not None and self.stock < 0:
            raise ValidationError({"stock": "El stock no puede ser negativo."})

    def __str__(self):
        return f"{self.code} - {self.name}"


class Order(models.Model):
    class Status(models.TextChoices):
        PENDIENTE = "pendiente", "Pendiente"
        EN_PREPARACION = "en_preparacion", "En preparación"
        LISTO = "listo", "Listo"
        ENTREGADO = "entregado", "Entregado"
        CANCELADO = "cancelado", "Cancelado"

    customer = models.ForeignKey(User, on_delete=models.PROTECT, related_name="orders")
    pickup_at = models.DateTimeField()
    observation = models.CharField(max_length=500, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDIENTE)
    total = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Pedido #{self.pk} ({self.get_status_display()})"


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="order_items")
    product_name = models.CharField(max_length=120)
    product_code = models.CharField(max_length=7)
    quantity = models.PositiveSmallIntegerField()
    unit_price = models.PositiveIntegerField()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["order", "product"], name="unique_product_per_order")
        ]

    @property
    def subtotal(self):
        return self.quantity * self.unit_price
