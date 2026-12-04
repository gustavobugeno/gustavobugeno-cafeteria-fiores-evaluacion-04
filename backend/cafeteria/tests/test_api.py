from datetime import datetime, time, timedelta

from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APITestCase

from cafeteria.models import Category, Order, Product, User


class CafeteriaAPITests(APITestCase):
    def setUp(self):
        self.manager = User.objects.create_user("manager", password="StrongPass123!", role="encargado")
        self.barista = User.objects.create_user("barista", password="StrongPass123!", role="barista")
        self.customer = User.objects.create_user("customer", password="StrongPass123!", role="cliente")
        self.other_customer = User.objects.create_user("other", password="StrongPass123!", role="cliente")
        self.category = Category.objects.create(name="Cafés")
        self.product = Product.objects.create(
            category=self.category, name="Latte", code="CAF-001", price=2500, stock=5
        )

    def authenticate(self, user):
        self.client.force_authenticate(user=user)

    def test_api_requires_authentication_and_reports_user_role(self):
        response = self.client.get("/api/productos/")
        self.assertEqual(response.status_code, 401)
        self.authenticate(self.customer)
        response = self.client.get("/api/me/")
        self.assertEqual(response.data["role"], "cliente")

    def test_customer_cannot_modify_catalog(self):
        self.authenticate(self.customer)
        response = self.client.post("/api/productos/", {"name": "Otro"})
        self.assertEqual(response.status_code, 403)

    def test_barista_can_read_orders_and_advance_their_status(self):
        order = Order.objects.create(
            customer=self.customer,
            pickup_at=timezone.make_aware(datetime.combine(timezone.localdate(), time(12))),
            total=100,
        )
        self.authenticate(self.barista)

        me_response = self.client.get("/api/me/")
        self.assertEqual(me_response.status_code, 200)
        self.assertEqual(me_response.data["role"], "barista")

        list_response = self.client.get("/api/pedidos/")
        self.assertEqual(list_response.status_code, 200)
        self.assertEqual([item["id"] for item in list_response.data["results"]], [order.id])
        detail_response = self.client.get(f"/api/pedidos/{order.id}/")
        self.assertEqual(detail_response.status_code, 200)

        for next_status in ["en_preparacion", "listo", "entregado"]:
            response = self.client.post(
                f"/api/pedidos/{order.id}/avanzar/",
                {"status": next_status},
                format="json",
            )
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.data["status"], next_status)

    def test_barista_cannot_modify_catalog(self):
        self.authenticate(self.barista)
        requests = [
            ("post", "/api/categorias/", {"name": "Nueva"}),
            ("patch", f"/api/categorias/{self.category.id}/", {"name": "Editada"}),
            ("delete", f"/api/categorias/{self.category.id}/", None),
            ("post", "/api/productos/", {"name": "Nuevo"}),
            ("patch", f"/api/productos/{self.product.id}/", {"name": "Editado"}),
            ("delete", f"/api/productos/{self.product.id}/", None),
        ]
        for method, url, data in requests:
            response = getattr(self.client, method)(url, data or {}, format="json")
            self.assertEqual(response.status_code, 403, f"{method.upper()} {url}")

    def test_product_price_validation_errors_are_field_keyed(self):
        self.authenticate(self.manager)
        response = self.client.post(
            "/api/productos/",
            {"category": self.category.id, "name": "Malo", "price": 99, "stock": 1},
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("price", response.data)

    def test_product_code_is_generated_on_create(self):
        self.authenticate(self.manager)
        response = self.client.post(
            "/api/productos/",
            {
                "category": self.category.id,
                "name": "Mocha",
                "price": 2900,
                "stock": 5,
                "available": True,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["code"], "CAF-002")
        self.assertEqual(Product.objects.get(pk=response.data["id"]).code, "CAF-002")

    def test_category_with_products_returns_conflict(self):
        self.authenticate(self.manager)
        response = self.client.delete(f"/api/categorias/{self.category.id}/")
        self.assertEqual(response.status_code, 409)

    def test_order_is_atomic_and_cancellation_restores_stock(self):
        self.authenticate(self.customer)
        pickup = (timezone.now() + timedelta(minutes=30)).isoformat()
        response = self.client.post(
            "/api/pedidos/",
            {"pickup_at": pickup, "items": [{"product": self.product.id, "quantity": 2}]},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 3)
        order_id = response.data["id"]
        cancel = self.client.post(f"/api/pedidos/{order_id}/cancelar/")
        self.assertEqual(cancel.status_code, 200)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 5)

    def test_order_cannot_exceed_ten_units_in_total(self):
        second_product = Product.objects.create(
            category=self.category, name="Americano", code="CAF-002", price=1800, stock=10
        )
        self.authenticate(self.customer)
        pickup = (timezone.now() + timedelta(minutes=30)).isoformat()
        response = self.client.post(
            "/api/pedidos/",
            {
                "pickup_at": pickup,
                "items": [
                    {"product": self.product.id, "quantity": 6},
                    {"product": second_product.id, "quantity": 5},
                ],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("items", response.data)
        self.assertEqual(Order.objects.count(), 0)
        self.product.refresh_from_db()
        second_product.refresh_from_db()
        self.assertEqual(self.product.stock, 5)
        self.assertEqual(second_product.stock, 10)

    def test_customer_cannot_read_another_customers_order(self):
        order = Order.objects.create(
            customer=self.other_customer,
            pickup_at=timezone.now() + timedelta(hours=1),
            total=100,
        )
        self.authenticate(self.customer)
        response = self.client.get(f"/api/pedidos/{order.id}/")
        self.assertEqual(response.status_code, 404)

    def test_manager_can_filter_orders_by_pickup_date(self):
        pickup = timezone.now() + timedelta(days=2)
        order = Order.objects.create(
            customer=self.customer,
            pickup_at=pickup,
            total=100,
        )
        self.authenticate(self.manager)
        response = self.client.get(
            "/api/pedidos/",
            {"date": timezone.localtime(pickup).date().isoformat()},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual([item["id"] for item in response.data["results"]], [order.id])

    def test_manager_cannot_skip_order_states(self):
        order = Order.objects.create(
            customer=self.customer,
            pickup_at=timezone.now() + timedelta(hours=1),
            total=100,
        )
        self.authenticate(self.manager)
        response = self.client.post(
            f"/api/pedidos/{order.id}/avanzar/", {"status": "listo"}, format="json"
        )
        self.assertEqual(response.status_code, 400)

    def test_customer_cannot_advance_own_order(self):
        order = Order.objects.create(
            customer=self.customer,
            pickup_at=timezone.now() + timedelta(hours=1),
            total=100,
        )
        self.authenticate(self.customer)
        response = self.client.post(
            f"/api/pedidos/{order.id}/avanzar/",
            {"status": "en_preparacion"},
            format="json",
        )
        self.assertEqual(response.status_code, 403)
