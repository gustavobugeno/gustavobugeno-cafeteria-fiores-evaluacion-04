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
El código de cada producto se genera automáticamente (`CAF-001`, `CAF-002`, etc.) y se muestra después de guardarlo.

## Despliegue

### Aplicación pública

- **Sitio para clientes y encargado:** [Cafetería Fiores](https://gustavobugeno-cafeteria-fiores-evaluacion-04.pages.dev)
- **Administración de Django:** [Panel admin](https://gustavobugeno-cafeteria-fiores.onrender.com/admin/)
- **API del backend:** [API](https://gustavobugeno-cafeteria-fiores.onrender.com/api/)
- **Repositorio:** [GitHub](https://github.com/gustavobugeno/gustavobugeno-cafeteria-fiores-evaluacion-04)

El sitio de Cloudflare Pages es el que se abre para usar la aplicación. Inicia sesión
con una cuenta existente; los clientes usan el catálogo y el encargado gestiona
productos y pedidos. El panel `/admin/` es para administración técnica de Django.
La raíz del backend no es una página web; la API está bajo `/api/`.

### Configuración de hosting

El backend está publicado en Render con la carpeta `backend` como directorio raíz.
El frontend está publicado en Cloudflare Pages con la carpeta `frontend` como
directorio raíz, el comando `npm run build` y la carpeta de salida `dist`.

Variables públicas necesarias para conectar ambos servicios:

- Render `CORS_ALLOWED_ORIGINS`: `https://gustavobugeno-cafeteria-fiores-evaluacion-04.pages.dev`
- Cloudflare Pages `VITE_API_URL`: `https://gustavobugeno-cafeteria-fiores.onrender.com`

En Render también se configuran `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=False`,
`DJANGO_ALLOWED_HOSTS`, `DATABASE_URL` y `DJANGO_TIME_ZONE`. `DATABASE_URL` y
`DJANGO_SECRET_KEY` son secretos: se guardan solo en las variables de entorno del
servicio, nunca en este repositorio.

Render Free puede suspender el servicio cuando está inactivo; la primera solicitud
después de una pausa puede tardar un poco. No publiques contraseñas de usuarios ni
valores secretos de producción.
