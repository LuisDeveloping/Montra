# MEMORY.md — Montra

Memoria del proyecto entre sesiones. Máximo ~50 líneas: resume o elimina lo que ya no aporte.

## Estado actual
- MVP v1 completo según la documentación de Notion:
  - 23 endpoints.
  - Pantallas de Resumen, Movimientos, Cuentas, Ahorros BN/BAC y Login.
- Esquema aplicado en Supabase (migración `0001_initial_schema`): RLS, vistas de saldos y 16 categorías.
- Pruebas: 53 unitarias y 62 en total con integración, todas pasan.
- Repositorio en GitHub: `LuisDeveloping/Montra`, rama `main`.
- Pantallas internas sin revisión visual con datos reales: falta que el usuario cree su cuenta en Supabase Auth.

## Aprendizajes y errores a evitar
- Si `uvicorn` dice `No module named 'jwt'`, se está usando el Python global: falta activar `.venv`.
- Un proceso de Vite que queda vivo bloquea el puerto 5173. Detén solo el que tú iniciaste.
- En SQLAlchemy, un `server_default` con texto se inserta como valor literal: usa `FetchedValue()`.
- No pongas `font-feature-settings: tnum` global: mete espacios raros junto a la puntuación. Usa la clase `.amount`.
- El plan Free de Supabase pausa el proyecto tras ~1 semana sin uso. Se reactiva desde el dashboard.

## Decisiones (y por qué)
- D-40: dependencias aprobadas, incluidas tzdata (zona horaria en Windows) y httpx (para pruebas).
- D-41: no se puede borrar una transferencia de un sobre u objetivo eliminado (`savings_deleted`), porque dejaría saldos imposibles de cuadrar.
- D-42: el "Total en CRC" es igual al `total_balance` del Resumen, para que haya una sola cifra de verdad.
- D-43: el JWT se valida con JWKS (sin secreto compartido) y la conexión va por el Session pooler, porque la red no tiene IPv6.
- `.env.example` usa `<tu-ref>` en lugar del ref real del proyecto, porque el repositorio es visible.

## Próximos pasos
- El usuario tiene pendiente:
  - crear su cuenta en Supabase Auth;
  - desactivar el registro público;
  - rotar la contraseña de la base de datos.
- Revisar juntos las pantallas internas con datos reales.
- Idea en evaluación: transferencias entre cuentas (BAC ↔ BN). Requiere una decisión nueva (D-44) antes de desarrollarla.
