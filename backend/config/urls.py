from django.contrib import admin
from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from cafeteria.views import CategoryViewSet, MeView, OrderViewSet, ProductViewSet

router = DefaultRouter()
router.register("categorias", CategoryViewSet, basename="categoria")
router.register("productos", ProductViewSet, basename="producto")
router.register("pedidos", OrderViewSet, basename="pedido")

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/auth/login/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/auth/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("api/me/", MeView.as_view(), name="me"),
    path("api/", include(router.urls)),
]
