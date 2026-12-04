from django.core.management.base import BaseCommand

from cafeteria.models import Category, Product, User


class Command(BaseCommand):
    help = "Carga cuatro categorías, veinte productos y usuarios demostrativos."

    def handle(self, *args, **options):
        categories = {}
        for name in ["Cafés", "Tés", "Pastelería", "Sandwiches"]:
            categories[name], _ = Category.objects.get_or_create(name=name)

        catalog = [
            ("CAF-001", "Espresso", "Cafés", 1500, 20, True),
            ("CAF-002", "Americano", "Cafés", 1800, 18, True),
            ("CAF-003", "Cappuccino", "Cafés", 2500, 15, True),
            ("CAF-004", "Latte", "Cafés", 2600, 16, True),
            ("CAF-005", "Mocha", "Cafés", 2900, 0, True),
            ("CAF-006", "Cold brew", "Cafés", 2800, 8, True),
            ("CAF-007", "Café descafeinado", "Cafés", 2000, 12, True),
            ("CAF-008", "Chocolate caliente", "Cafés", 2400, 10, True),
            ("CAF-009", "Té negro", "Tés", 1300, 20, True),
            ("CAF-010", "Té verde", "Tés", 1400, 20, True),
            ("CAF-011", "Té chai", "Tés", 2200, 12, True),
            ("CAF-012", "Infusión de hierbas", "Tés", 1500, 8, True),
            ("CAF-013", "Croissant", "Pastelería", 1900, 14, True),
            ("CAF-014", "Brownie", "Pastelería", 2100, 10, True),
            ("CAF-015", "Queque de zanahoria", "Pastelería", 2300, 7, True),
            ("CAF-016", "Muffin de arándanos", "Pastelería", 1800, 0, True),
            ("CAF-017", "Galleta de avena", "Pastelería", 1000, 25, True),
            ("CAF-018", "Tostadas con palta", "Sandwiches", 3900, 9, True),
            ("CAF-019", "Sandwich caprese", "Sandwiches", 4200, 6, True),
            ("CAF-020", "Sandwich de pollo", "Sandwiches", 4500, 0, False),
        ]
        for code, name, category, price, stock, available in catalog:
            Product.objects.update_or_create(
                code=code,
                defaults={
                    "name": name,
                    "category": categories[category],
                    "price": price,
                    "stock": stock,
                    "available": available,
                },
            )

        accounts = [
            ("encargado", "EncargadoDemo123!", "encargado"),
            ("barista", "BaristaDemo123!", "barista"),
            ("cliente1", "ClienteDemo123!", "cliente"),
            ("cliente2", "ClienteDemo123!", "cliente"),
        ]
        for username, password, role in accounts:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={"role": role, "email": f"{username}@fiores.local"},
            )
            if created:
                user.set_password(password)
                user.save(update_fields=["password"])
            elif user.role != role:
                user.role = role
                user.save(update_fields=["role"])
        self.stdout.write(self.style.SUCCESS("Catálogo de demostración y cuatro usuarios listos."))
