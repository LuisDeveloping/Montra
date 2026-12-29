# AGENTS.md — Montra

Aplicación web personal, de un solo usuario, para controlar las finanzas en colones (CRC): las cuentas del BN y del BAC, los ingresos y gastos, los sobres de ahorro (BN) y los objetivos de ahorro (BAC).
La especificación completa vive en Notion, en la página **Montra** (1 Producto, 2 RF/RN, 3 Especificación técnica, 4 Registro de decisiones, 5 Contratos de API, 6 Bocetos), y es la fuente de verdad.

## Stack y estructura
- Backend: Python 3.11+ (el venv usa 3.13), FastAPI, Pydantic v2, SQLAlchemy 2.1, Alembic, psycopg 3, PyJWT. Las versiones están fijadas en `backend/requirements*.txt`.
- Frontend: React 19, TypeScript 7 en modo estricto, Vite 8, Tailwind CSS 4, React Router 7 (modo declarativo) y supabase-js.
- Datos y auth: Supabase (Postgres, Auth con llaves asimétricas ES256, RLS), proyecto "Montra" en us-east-1, plan Free.
- `backend/app/domain/`: fórmulas de saldo y reglas de bloqueo, en funciones puras sin acceso a la base.
- `backend/app/repositories/` → `services/` → `routers/`: las consultas, los casos de uso con su transacción y un router por dominio.
- `backend/app/db.py`: la sesión de cada petición, que fija el rol `authenticated` y los claims del JWT para que RLS aplique.
- `backend/app/errors.py`: el formato de error y los mensajes en español de cada código de negocio.
- `backend/alembic/versions/`: las migraciones, escritas a mano en SQL (tablas, checks, RLS, vistas de saldos, semillas).
- `frontend/src/lib/api.ts`: el único punto de acceso a la API. `lib/format.ts` formatea colones y fechas.
- `frontend/src/state/data.tsx`: la caché (`useApi`), la invalidación tras cada cambio y los avisos (toasts).

## Comandos
Backend, desde `backend/` en Windows. Si el prompt no muestra `(.venv)`, se está usando el Python global y faltan módulos.
```
.venv\Scripts\activate
uvicorn app.main:app --reload          # http://localhost:8000/docs
pytest                                 # pruebas unitarias
$env:RUN_INTEGRATION=1; pytest         # + integración contra Supabase (PowerShell)
alembic upgrade head                   # aplica las migraciones pendientes
```
Frontend, desde `frontend/`:
```
npm run dev                            # http://localhost:5173 (proxy de /api al puerto 8000)
npm run build                          # tsc estricto + build
npm run lint                           # oxlint
```

## Convenciones
- La interfaz, los mensajes de error y los comentarios van en español. Los identificadores de código y las rutas de la API van en inglés.
- La API vive bajo `/api/v1` y sigue exactamente la página 5 de Notion (rutas, cuerpos y códigos).
- Los errores siempre tienen la forma `{"error": {"code", "message", "details"}}`: 401, 404, 409 para reglas de negocio y 422 para validación.
- Cada endpoint nuevo sigue el mismo camino: schema → repository → service → router. Referencias: `routers/savings.py` y `services/savings.py`.
- Los schemas de entrada heredan de `RequestModel` (`extra="forbid"`) en `schemas/common.py`.
- Frontend:
  - Los componentes son funcionales y los datos se piden siempre con `useApi`. Referencia: `pages/Savings.tsx`.
  - Se usan los tokens de color definidos en `src/index.css` (paper, ink, green, carmine, gold). No se introducen colores sueltos.
  - Cada pantalla nueva tiene que verse bien en el móvil y ser usable con teclado.

## Reglas de dominio / trampas conocidas
- **Dinero:**
  - Es `Decimal` en Python y `NUMERIC(14,2)` en la base, y viaja como string en JSON.
  - Nunca se usa `float`, ni en el backend ni en el frontend: `formatCRC` trabaja sobre el string.
- **Saldos:** nunca se guardan. Los calculan las vistas `v_account_balances`, `v_envelope_balances` y `v_goal_balances`, que usan `security_invoker`.
- **Fechas:**
  - "Hoy" y los cortes de mes se calculan con `America/Costa_Rica`: en el backend con `today_cr()` y `month_bounds()`, en el frontend con `todayCR()`.
  - En el frontend no se usa `toISOString()` para sacar el día, porque devuelve la fecha en UTC.
- **Seguridad:**
  - Cada consulta filtra por `user_id` de forma explícita, aunque RLS exista. RLS es la segunda barrera, no la única.
  - La `service_role` key no se usa nunca.
- **Concurrencia:** cualquier operación que cambie saldos bloquea la cuenta (o el movimiento) con `with_for_update()` y `populate_existing=True` antes de validar la regla.
- **Transacción:** la sesión depende de `Depends(get_session, scope="function")`, así que el commit ocurre antes de responder. No se cambia ese scope.
- **Modelo del dominio:**
  - Hay una cuenta por banco.
  - Los sobres pertenecen al BN y los objetivos al BAC.
  - Hay dos tipos de transferencia, y ninguno cuenta como ingreso ni gasto:
    - **interna** (tabla `transfers`): entre una cuenta y su propio ahorro;
    - **entre cuentas** (tabla `account_transfers`, v1.1): entre la cuenta del BN y la del BAC. Para borrarla hay que comprobar que la cuenta de destino no quede en negativo.
- **Bloqueos (409):** sus códigos están en `errors.py` y `domain/rules.py`. Entre ellos:
  - `closing_transfer_locked`: no se puede borrar el retiro que cerró un objetivo.
  - `savings_deleted`: no se puede borrar una transferencia de un sobre u objetivo eliminado.
  - Un código nuevo también tiene que agregarse a la tabla de errores de la página 5 de Notion.
- **Migraciones:**
  - Una migración ya aplicada nunca se edita: cada cambio va en una revisión nueva.
  - Toda tabla nueva lleva RLS, políticas por operación con `(select auth.uid()) = user_id` y permisos revocados al rol `anon`.
- **Pruebas de integración:** escriben en la base real de Supabase. Crean usuarios temporales y los borran al terminar, y deben dejar la base como estaba.

## Límites
- ✅ Siempre:
  - Respetar la documentación de Notion y las reglas de dominio de este archivo.
  - Mantener los textos en español.
  - Correr las pruebas antes de dar algo por terminado.
  - Actualizar `MEMORY.md` al terminar cada tarea.
- ⚠️ Pregunta antes:
  - Agregar dependencias nuevas (T-02).
  - Crear archivos o carpetas nuevos fuera del patrón existente.
  - Cambiar el formato de la API, el esquema de la base o una regla de negocio. Cualquier cambio a lo documentado se registra como una decisión nueva D-xx en la página 4 de Notion (D-39).
  - Hacer commits o push.
- 🚫 Nunca:
  - Leer, mostrar o subir los `.env`. Esto incluye el `.env` de la raíz con `NOTION_KEY`.
  - Escribir credenciales en el código o en archivos versionados. Los `.env.example` usan `<tu-ref>`.
  - Usar la `service_role` key.
  - Desactivar RLS.
  - Borrar datos reales del usuario en Supabase.
  - Editar una migración ya aplicada.

## Forma de trabajar
- Antes de tocar código, lee la página de Notion que corresponda.
- Si la tarea cruza capas (base + API + frontend) o hay ambigüedad, presenta un plan antes de empezar.
- Haz solo lo que se pide, en cambios pequeños y enfocados. No reescribas lo que ya funciona.
- Si algo de la documentación es ambiguo o contradictorio, pregunta. No lo decidas por tu cuenta.
- Al terminar, resume:
  - qué cambiaste y por qué;
  - qué verificaste;
  - qué decisiones quedan pendientes de revisión.

## Memoria
- Al empezar, lee `MEMORY.md` para conocer el estado del proyecto y las decisiones tomadas.
- Al terminar una tarea, actualízalo con el estado actual, las decisiones importantes (con su porqué) y los errores a evitar.
- Mantenlo breve, de unas 50 líneas como máximo: resume o elimina lo que ya no aporte.
- Si algo se convierte en una regla permanente, propón moverlo a `AGENTS.md` en lugar de dejarlo en la memoria.
- Nunca guardes datos sensibles en la memoria: ni claves, ni tokens, ni datos personales.

## Verificación
- Backend:
  - `pytest` debe pasar completo: hoy son 58 pruebas unitarias.
  - Si el cambio toca la base o los routers, corre también `$env:RUN_INTEGRATION=1; pytest` (hoy son 69 en total).
- Frontend: `npm run build` sin errores y `npm run lint` sin errores nuevos.
- Endpoints: revisa `/docs` (OpenAPI) y prueba los casos de error (401, 404, 409, 422).
- Esquema: después de una migración, revisa los advisors de Supabase (seguridad y rendimiento).
- Interfaz: pruébala en el navegador en escritorio y en ancho móvil.
