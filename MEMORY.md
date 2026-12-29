# MEMORY.md — Montra

Memoria del proyecto entre sesiones. Máximo ~50 líneas: resume o elimina lo que ya no aporte.

## Estado actual
- MVP cerrado. Trabajamos en la v1.1.
- v1.1: transferencias entre cuentas BN ↔ BAC (D-44), hechas y probadas.
  - Migración `0002_account_transfers` aplicada en Supabase.
  - 25 endpoints.
  - Pruebas: 58 unitarias y 69 en total con integración, todas pasan.
- Repositorio en GitHub: `LuisDeveloping/Montra`, rama `main`. La v1.1 ya está subida.
- El usuario ya creó su cuenta en Supabase Auth y 2 cuentas bancarias. Esos datos son reales: no se tocan.

## Aprendizajes y errores a evitar
- Si `uvicorn` dice `No module named 'jwt'`, se está usando el Python global: falta activar `.venv`.
- Vite tarda unos segundos en abrir el puerto 5173. Al terminar, comprueba que los servidores que levantaste ya no estén escuchando.
- En SQLAlchemy, un `server_default` con texto se inserta como valor literal: usa `FetchedValue()`.
- No pongas `font-feature-settings: tnum` global: mete espacios raros junto a la puntuación. Usa la clase `.amount`.
- El plan Free de Supabase pausa el proyecto tras ~1 semana sin uso. Se reactiva desde el dashboard.
- Si el backend responde 401 a todo justo después de iniciar sesión, primero reinicia `uvicorn`. `auth.py` escribe en la terminal el motivo del rechazo (`JWT rechazado: ...`). Las pruebas de integración reemplazan `get_current_user`, así que no prueban tokens reales.
- Antes de afirmar una funcionalidad en el README, compárala con Notion. (Pasó con el "monto meta" de los objetivos, que está en el backlog.)

## Decisiones (y por qué)
- D-41: no se puede borrar una transferencia de un sobre u objetivo eliminado (`savings_deleted`), porque dejaría saldos imposibles de cuadrar.
- D-42: el "Total en CRC" es igual al `total_balance` del Resumen, para que haya una sola cifra de verdad.
- D-43: el JWT se valida con JWKS (sin secreto compartido) y la conexión va por el Session pooler, porque la red no tiene IPv6.
- D-44 (v1.1): transferencias entre cuentas.
  - No son ingreso ni gasto, ni cuentan en las tarjetas, igual que las internas.
  - Solo se eliminan; no se editan.
  - Sin comisión: si el banco cobra, se registra como un gasto aparte.
  - Tabla propia (`account_transfers`), en lugar de mezclarlas con `transfers`, que exige un sobre u objetivo.
  - Código nuevo `account_has_transfers`.
- D-45: se crearon `AGENTS.md` y `MEMORY.md`, que reemplazan al `PROGRESS.md` planeado.
- `.env.example` usa `<tu-ref>` en lugar del ref real, porque el repositorio es visible.

## Próximos pasos
- Pendiente del usuario: desactivar el registro público y rotar la contraseña de la base de datos.
- Advisor nuevo de Supabase: "Leaked password protection" desactivado. Es un ajuste de Auth que hace el usuario.
- Backlog en Notion: alerta de ₡25 000, archivar cuentas, monto meta en objetivos, logos.
