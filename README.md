# Cafetería Fiores

Aplicación web para consultar el catálogo de una cafetería, realizar pedidos y
administrar productos y estados de pedidos. El frontend está desarrollado con
React/Vite y la API con Django REST Framework.

## Ejecutar localmente

### Backend

Desde la raíz del proyecto, ejecutar en una terminal:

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

El servidor queda disponible en `http://127.0.0.1:8000/` y los endpoints de la API
están bajo `http://127.0.0.1:8000/api/`. El proceso debe seguir ejecutándose mientras
se utiliza el frontend. La clave del ejemplo es solo para desarrollo local.

### Frontend

En una segunda terminal, desde la raíz del proyecto:

```cmd
cd frontend
npm install
npm run dev
```

El sitio queda disponible en `http://localhost:5173`.

## Variables de entorno

- `DJANGO_SECRET_KEY`: clave secreta obligatoria de Django.
- `DJANGO_DEBUG`: `True` solo en desarrollo.
- `DJANGO_ALLOWED_HOSTS`: hosts separados por comas.
- `DJANGO_TIME_ZONE`: zona horaria.
- `DATABASE_URL`: URL PostgreSQL en producción; SQLite se usa sin este valor.
- `CORS_ALLOWED_ORIGINS`: orígenes React separados por comas.
- `VITE_API_URL`: URL pública o local del backend.

Los valores reales se configuran en el entorno local o en el panel del servicio de
despliegue; no se guardan en el repositorio.

## Cuentas de demostración

| Usuario | Acceso |
|---|---|
| encargado | Panel de encargado |
| barista | Panel de pedidos |
| cliente1 | Panel de cliente |
| cliente2 | Panel de cliente |
| Admin | Administración de Django (`/admin/`) |

El comando `seed_demo` crea datos y cuentas de prueba para el entorno local. No debe
ejecutarse contra la base de datos de producción. Las contraseñas no se publican en
este repositorio; las cuentas de producción deben tener credenciales propias.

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

Los resultados paginados usan 10 elementos por página. Los parámetros `search`,
`category`, `available`, `status` y `date` permiten buscar y filtrar. El código de
cada producto se genera automáticamente (`CAF-001`, `CAF-002`, etc.) y se muestra
después de guardarlo.

## Despliegue

### Aplicación pública

- **Sitio para clientes y encargado:** [Cafetería Fiores](https://gustavobugeno-cafeteria-fiores-evaluacion-04.pages.dev)
- **Administración de Django:** [Panel admin](https://gustavobugeno-cafeteria-fiores.onrender.com/admin/)
- **API del backend:** [API](https://gustavobugeno-cafeteria-fiores.onrender.com/api/)
- **Repositorio:** [GitHub](https://github.com/gustavobugeno/gustavobugeno-cafeteria-fiores-evaluacion-04)

El sitio de Cloudflare Pages es la entrada pública a la aplicación. Después de
autenticarse, el cliente accede al catálogo y a sus pedidos; el encargado gestiona
productos y pedidos. El panel `/admin/` corresponde a la administración técnica de
Django. La raíz del backend no es una página web; la API está bajo `/api/`.

### Configuración de hosting

El backend está publicado en Render con la carpeta `backend` como directorio raíz.
El frontend está publicado en Cloudflare Pages con la carpeta `frontend` como
directorio raíz, el comando `npm run build` y la carpeta de salida `dist`.

Variables que conectan ambos servicios:

- Render `CORS_ALLOWED_ORIGINS`: `https://gustavobugeno-cafeteria-fiores-evaluacion-04.pages.dev`
- Cloudflare Pages `VITE_API_URL`: `https://gustavobugeno-cafeteria-fiores.onrender.com`

Render también requiere `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=False`,
`DJANGO_ALLOWED_HOSTS`, `DATABASE_URL` y `DJANGO_TIME_ZONE`. `DATABASE_URL` y
`DJANGO_SECRET_KEY` son secretos y se guardan únicamente como variables de entorno
del servicio, nunca en este repositorio.

Render Free puede suspender el servicio cuando está inactivo, por lo que la primera
solicitud tras una pausa puede tardar un poco. Las contraseñas de usuarios y los
valores secretos de producción no deben publicarse.
