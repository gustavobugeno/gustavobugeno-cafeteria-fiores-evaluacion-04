# Bitácora de uso de IA

## Solicitudes y decisiones

1. **Solicitud:** Diseñar el modelo, API y validaciones. **Resultado:** Se generó una estructura Django REST inicial. **Corrección:** verifique permisos, migraciones y reglas con pruebas propias.
2. **Solicitud:** Construir el frontend React con sesión y navegación por rol. **Resultado:** Se obtuvo una SPA con rutas protegidas. **Corrección:** añadí manejo explícito de renovación, cierre de sesión y estados de carga/error.
3. **Solicitud:** Preparar datos demostrativos. **Resultado:** Se creó un comando de carga. **Corrección:** confirmé que existan cuatro categorías, veinte productos y tres usuarios.

## Errores detectados y corregidos

1. La primera guía de terminal usó sintaxis de PowerShell (`$env:`), aunque se estaba usando CMD. Se corrigió con comandos `set` y se actualizaron las instrucciones del README.
2. El encargado recibía un 400 al intentar crear un pedido, cuando la regla de acceso requiere 403. Se cambió la respuesta y se conserva la verificación de rol en la API.
3. La autorización del endpoint de avance comparaba el nombre `advance`, pero la acción real era `avanzar`; un cliente podía intentar avanzar su propio pedido. Se corrigió la comprobación y se añadió una prueba que exige 403.
4. El frontend borraba los tokens si fallaba la renovación, pero no redirigía al login. Se agregó el aviso de sesión vencida y la redirección automática.
5. La regla de máximo de unidades estaba aplicada por producto y no al pedido completo. Se añadió la validación total en la API, una prueba de rechazo sin cambios de stock y el límite correspondiente en el carrito.
