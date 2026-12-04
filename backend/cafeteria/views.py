from django.db.models import ProtectedError
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Category, Order, Product
from .permissions import CatalogRolePermission, IsOrderStaff
from .serializers import (
    CategorySerializer,
    OrderCreateSerializer,
    OrderSerializer,
    ProductSerializer,
    UserSerializer,
)
from .services import cancel_order, transition_order


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)


class ConflictDeleteMixin:
    conflict_message = "No se puede eliminar porque existen registros relacionados."

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        try:
            self.perform_destroy(instance)
        except ProtectedError:
            return Response({"detail": self.conflict_message}, status=status.HTTP_409_CONFLICT)
        return Response(status=status.HTTP_204_NO_CONTENT)


class CategoryViewSet(ConflictDeleteMixin, viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [CatalogRolePermission]
    search_fields = ["name"]

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance.products.exists():
            return Response(
                {"detail": "No se puede eliminar una categoría que contiene productos."},
                status=status.HTTP_409_CONFLICT,
            )
        return super().destroy(request, *args, **kwargs)


class ProductViewSet(ConflictDeleteMixin, viewsets.ModelViewSet):
    queryset = Product.objects.select_related("category").all()
    serializer_class = ProductSerializer
    permission_classes = [CatalogRolePermission]
    search_fields = ["name", "code"]
    filterset_fields = ["category", "available"]
    conflict_message = "No se puede eliminar un producto incluido en un pedido."


class OrderViewSet(viewsets.ModelViewSet):
    serializer_class = OrderSerializer
    http_method_names = ["get", "post", "head", "options"]

    def get_permissions(self):
        if self.action == "avanzar":
            return [IsAuthenticated(), IsOrderStaff()]
        return [IsAuthenticated()]

    def get_queryset(self):
        queryset = Order.objects.select_related("customer").prefetch_related("items")
        if self.request.user.role in {"encargado", "barista"}:
            queryset = queryset
            day = self.request.query_params.get("date")
            if day:
                try:
                    target_day = timezone.datetime.fromisoformat(day).date()
                except ValueError as exc:
                    raise ValidationError({"date": "Usa una fecha válida con formato YYYY-MM-DD."}) from exc
                queryset = queryset.filter(pickup_at__date=target_day)
            else:
                queryset = queryset.filter(pickup_at__date=timezone.localdate())
            state = self.request.query_params.get("status")
            if state:
                queryset = queryset.filter(status=state)
            return queryset
        return queryset.filter(customer=self.request.user)

    def get_serializer_class(self):
        if self.action == "create":
            return OrderCreateSerializer
        return self.serializer_class

    def retrieve(self, request, *args, **kwargs):
        if request.user.role not in {"encargado", "barista"}:
            order_id = kwargs.get("pk")
            if not Order.objects.filter(pk=order_id, customer=request.user).exists():
                raise NotFound("El pedido no existe.")
        return super().retrieve(request, *args, **kwargs)

    def create(self, request, *args, **kwargs):
        if request.user.role != "cliente":
            return Response(
                {"detail": "Solo los clientes pueden crear pedidos."},
                status=status.HTTP_403_FORBIDDEN,
            )
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        order = serializer.save()
        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def cancelar(self, request, pk=None):
        order = self.get_object()
        if request.user.role != "cliente":
            return Response({"detail": "Solo el cliente puede cancelar su pedido."}, status=403)
        order = cancel_order(order)
        return Response(OrderSerializer(order).data)

    @action(detail=True, methods=["post"])
    def avanzar(self, request, pk=None):
        order = self.get_object()
        next_status = request.data.get("status")
        if not next_status:
            raise ValidationError({"status": "Este campo es obligatorio."})
        order = transition_order(order, next_status)
        return Response(OrderSerializer(order).data)
