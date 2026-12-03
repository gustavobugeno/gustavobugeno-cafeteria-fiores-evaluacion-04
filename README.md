# Cafetería Fiores

API RESTful con Django REST Framework y cliente React/Vite.

## Ejecutar localmente

### Backend

```cmd
cd backend
python -m pip install -r requirements.txt
set "DJANGO_SECRET_KEY=clave-solo-para-desarrollo-local"
set "DJANGO_DEBUG=True"
set "DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1"
set "CORS_ALLOWED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173"
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

La API queda en `http://127.0.0.1:8000/api/`.
Mantén esta ventana abierta. La clave indicada es solo para desarrollo local.

### Frontend

Abre otra ventana de CMD desde la raíz del proyecto:

```cmd
cd frontend
npm install
npm run dev
```

El sitio queda en `http://localhost:5173`.

## Variables de entorno

- `DJANGO_SECRET_KEY`: clave secreta obligatoria de Django.
- `DJANGO_DEBUG`: `True` solo en desarrollo.
- `DJANGO_ALLOWED_HOSTS`: hosts separados por comas.
- `DJANGO_TIME_ZONE`: zona horaria.
- `DATABASE_URL`: URL PostgreSQL en producción; SQLite se usa sin este valor.
- `CORS_ALLOWED_ORIGINS`: orígenes React separados por comas.
- `VITE_API_URL`: URL pública o local del backend.

No incluya valores reales en el repositorio.

## Cuentas de demostración

| Usuario | Acceso |
|---|---|
| encargado | Panel de encargado |
| cliente1 | Panel de cliente |
| cliente2 | Panel de cliente |
| Admin | Administración de Django (`/admin/`) |

Las contraseñas se configuran directamente en cada entorno y no se guardan en este
repositorio. Cambia las contraseñas iniciales antes de publicar la aplicación.

## Endpoints principales

| Método | URL | Descripción |
|---|---|---|
| POST | `/api/auth/login/` | Inicio de sesión JWT |
| POST | `/api/auth/refresh/` | Renovación del access token |
| GET | `/api/me/` | Usuario y rol conectado |
| GET, POST | `/api/categorias/` | Listado y creación |
| GET, PATCH, PUT, DELETE | `/api/categorias/{id}/` | Detalle y modificación |
| GET, POST | `/api/productos/` | Catálogo paginado y creación |
| GET, PATCH, PUT, DELETE | `/api/productos/{id}/` | Detalle y modificación |
| GET, POST | `/api/pedidos/` | Pedidos del usuario o del día |
| GET | `/api/pedidos/{id}/` | Detalle propio/encargado |
| POST | `/api/pedidos/{id}/cancelar/` | Cancelar pedido pendiente |
| POST | `/api/pedidos/{id}/avanzar/` | Avanzar estado como encargado |

Los resultados paginados usan 10 elementos por página. Los parámetros `search`, `category`, `available`, `status` y `date` permiten buscar y filtrar.

## Despliegue

Pendiente de publicar desde las cuentas de hosting:

- URL pública del backend: por completar.
- URL pública del frontend: por completar.

En producción configura `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=False`, `DJANGO_ALLOWED_HOSTS`,
`DATABASE_URL`, `CORS_ALLOWED_ORIGINS` y `VITE_API_URL` en los paneles de los servicios.
No reutilices la clave local ni subas claves privadas al repositorio.
