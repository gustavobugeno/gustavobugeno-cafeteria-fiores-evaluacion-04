from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsOrderStaff(BasePermission):
    message = "Esta acción está disponible solo para el personal de pedidos."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role in {"encargado", "barista"}
        )


class CatalogRolePermission(BasePermission):
    message = "Solo el encargado puede modificar el catálogo."

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return bool(request.user and request.user.is_authenticated)
        return bool(request.user and request.user.is_authenticated and request.user.role == "encargado")
