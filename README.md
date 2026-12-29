<a name="readme-top"></a>

<div align="center">

<img src="frontend/public/favicon.svg" alt="Montra" width="72" height="72" />

# Montra

**Finanzas personales en colones: cuentas, movimientos y ahorro.**

Una aplicación web para llevar el control del dinero en las cuentas del BN y del BAC:
ingresos, gastos, sobres de ahorro y objetivos, con montos exactos al céntimo.

![Python](https://img.shields.io/badge/Python-3.11%2B-1e5a43?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.167-1e5a43?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-19-1e5a43?logo=react&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-strict-1e5a43?logo=typescript&logoColor=white)
![Supabase](https://img.shields.io/badge/Supabase-Postgres%20%2B%20Auth-1e5a43?logo=supabase&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/Tailwind%20CSS-4-1e5a43?logo=tailwindcss&logoColor=white)

[Funcionalidades](#funcionalidades) ·
[Arquitectura](#arquitectura) ·
[Puesta en marcha](#puesta-en-marcha) ·
[API](#api) ·
[Pruebas](#pruebas) ·
[Seguridad](#seguridad)

</div>

---

## Funcionalidades

| Área | Qué permite hacer |
| --- | --- |
| **Resumen** | Saldo total, ingresos y gastos del mes y lo disponible para ahorrar. |
| **Movimientos** | Registrar, editar y eliminar ingresos y gastos por categoría. Un historial unificado reúne movimientos y transferencias de ahorro, con filtros por tipo y banco, búsqueda y paginación. |
| **Cuentas** | Una cuenta por banco (BN y BAC) con su saldo inicial. El saldo actual se calcula a partir del historial. |
| **Transferencias entre cuentas** | Mover dinero entre la cuenta del BN y la Planilla del BAC, en ambas direcciones. No cuenta como ingreso ni gasto. |
| **Ahorro BN: sobres** | Separar dinero en sobres, con depósitos y retiros parciales. |
| **Ahorro BAC: objetivos** | Objetivos con fecha de vencimiento opcional; el dinero entra desde la Planilla. El único retiro es total y cierra el objetivo. |
| **Reglas de negocio** | Ninguna operación puede dejar un saldo en negativo, ni borrar una cuenta con historial o un sobre con dinero. Cada bloqueo devuelve un `409` con un código y un mensaje claros. |

> [!NOTE]
> Montra es una aplicación personal de un solo usuario. No hay registro público: la cuenta se crea directamente en Supabase.

## Arquitectura

```mermaid
%%{init: {'theme':'base','themeVariables':{'primaryColor':'#edf1ec','primaryTextColor':'#15241d','primaryBorderColor':'#1e5a43','lineColor':'#1e5a43','fontFamily':'ui-sans-serif, system-ui'}}}%%
flowchart LR
    U([Navegador]) --> FE[Frontend<br/>React + Vite]
    FE -- "inicio de sesión" --> AUTH[(Supabase Auth)]
    FE -- "REST /api/v1<br/>Bearer JWT" --> BE[Backend<br/>FastAPI]
    BE -- "verifica firma<br/>(JWKS)" --> AUTH
    BE -- "SQL con rol authenticated<br/>+ RLS" --> DB[(Supabase<br/>Postgres)]
```

El frontend solo habla con Supabase para iniciar sesión. Todo acceso a los datos pasa por la API, que valida el token y aplica las reglas de negocio. Postgres aplica Row Level Security como segunda barrera.

### Stack

| Capa | Tecnologías |
| --- | --- |
| **Backend** | Python 3.11+, FastAPI, Pydantic v2, SQLAlchemy 2, Alembic, psycopg 3, PyJWT |
| **Frontend** | React 19, TypeScript estricto, Vite, Tailwind CSS 4, React Router 7, supabase-js |
| **Datos y auth** | Supabase: Postgres, Auth con llaves asimétricas y Row Level Security |
| **Calidad** | pytest (unitarias e integración), `tsc` estricto, oxlint |

### Decisiones de diseño

- **Dinero exacto.** Los montos son `NUMERIC(14,2)` en la base y `Decimal` en Python, y viajan como *string* en JSON. No hay errores de punto flotante.
- **Saldos derivados.** Los saldos no se guardan. Unas vistas con `security_invoker` los calculan a partir del saldo inicial, los movimientos y las transferencias.
- **Hora de Costa Rica.** "Hoy" y los cortes de mes se calculan con `America/Costa_Rica`.
- **Errores uniformes.** Todo error responde `{"error": {"code", "message", "details"}}` con mensajes en español.
- **Esquema versionado.** Las migraciones de Alembic están escritas a mano en SQL: tablas, *checks*, índices, políticas RLS, vistas y categorías iniciales.

## Estructura del proyecto

```
montra/
├── backend/
│   ├── alembic/              # migraciones (esquema, RLS, vistas, semillas)
│   ├── app/
│   │   ├── domain/           # fórmulas de saldo y reglas de bloqueo (sin E/S)
│   │   ├── repositories/     # consultas SQLAlchemy, siempre filtradas por usuario
│   │   ├── services/         # casos de uso y transacciones
│   │   ├── routers/          # un router por dominio
│   │   ├── schemas/          # contratos Pydantic de entrada y salida
│   │   ├── auth.py           # verificación del JWT de Supabase (JWKS)
│   │   ├── db.py             # sesión por petición con rol y claims del usuario
│   │   └── main.py
│   └── tests/
│       ├── unit/
│       └── integration/
└── frontend/
    └── src/
        ├── components/       # formularios, diálogos, historial, layout
        ├── lib/              # cliente de API, formato de colones, tipos
        ├── pages/            # Resumen, Movimientos, Cuentas, Ahorros, Login
        └── state/            # sesión y caché de datos
```

## Puesta en marcha

### Requisitos

- Python 3.11 o superior
- Node.js 22 o superior
- Un proyecto de [Supabase](https://supabase.com)

### 1. Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate             # Windows; en macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
copy .env.example .env             # en macOS/Linux: cp. Luego completa los valores
alembic upgrade head               # crea el esquema completo en Supabase
uvicorn app.main:app --reload      # http://localhost:8000/docs
```

> [!TIP]
> Si `uvicorn` falla con `ModuleNotFoundError`, el entorno virtual no está activo. El prompt debe empezar con `(.venv)`.

### 2. Frontend

```bash
cd frontend
npm install
copy .env.example .env             # URL y llave publicable de Supabase
npm run dev                        # http://localhost:5173
```

En desarrollo, Vite redirige `/api` al backend en el puerto 8000.

### 3. Usuario

Crea tu usuario en Supabase, en **Authentication → Users → Add user**. Después desactiva **Allow new users to sign up** para que nadie más pueda registrarse.

### Variables de entorno

| Archivo | Variable | Descripción |
| --- | --- | --- |
| `backend/.env` | `DATABASE_URL` | Cadena de conexión de Postgres. Sin IPv6, usa la del *Session pooler* (puerto 5432). |
| `backend/.env` | `SUPABASE_URL` | URL del proyecto, sin barra final. |
| `backend/.env` | `CORS_ORIGINS` | Orígenes permitidos en JSON, por ejemplo `["http://localhost:5173"]`. |
| `frontend/.env` | `VITE_SUPABASE_URL` | URL del proyecto. |
| `frontend/.env` | `VITE_SUPABASE_PUBLISHABLE_KEY` | Llave publicable (`sb_publishable_…`), segura en el navegador. |

> [!IMPORTANT]
> Los archivos `.env` nunca se suben al repositorio. La llave `service_role` no se usa en ninguna parte del proyecto.

## API

Todos los endpoints viven bajo `/api/v1`. La documentación interactiva (OpenAPI) está en `http://localhost:8000/docs`.

<details>
<summary><strong>Ver los 25 endpoints</strong></summary>

| Método | Ruta | Descripción |
| --- | --- | --- |
| `GET` | `/summary` | Saldo total y métricas del mes |
| `GET` | `/categories` | Categorías de ingreso y gasto |
| `GET` · `POST` | `/accounts` | Listar y crear cuentas |
| `GET` · `PATCH` · `DELETE` | `/accounts/{id}` | Consultar, editar y eliminar una cuenta |
| `GET` · `POST` | `/movements` | Historial unificado y registro de movimientos |
| `GET` · `PATCH` · `DELETE` | `/movements/{id}` | Consultar, editar y eliminar un movimiento |
| `DELETE` | `/transfers/{id}` | Revertir una transferencia de ahorro |
| `POST` | `/account-transfers` | Transferir entre la cuenta del BN y la del BAC |
| `DELETE` | `/account-transfers/{id}` | Revertir una transferencia entre cuentas |
| `GET` | `/savings/bn` | Sobres del BN con sus saldos |
| `GET` | `/savings/bac` | Objetivos del BAC con sus saldos |
| `POST` | `/envelopes` | Crear un sobre |
| `PATCH` · `DELETE` | `/envelopes/{id}` | Editar y eliminar un sobre |
| `POST` | `/envelopes/{id}/deposit` | Depositar en un sobre |
| `POST` | `/envelopes/{id}/withdraw` | Retirar de un sobre |
| `POST` | `/goals` | Crear un objetivo |
| `PATCH` · `DELETE` | `/goals/{id}` | Editar y eliminar un objetivo |
| `POST` | `/goals/{id}/deposit` | Abonar a un objetivo |
| `POST` | `/goals/{id}/withdraw-all` | Retirar el total y cerrar el objetivo |

Códigos de error: `401` sin sesión válida, `404` recurso inexistente o ajeno, `409` regla de negocio, `422` validación.

</details>

## Pruebas

```bash
cd backend
pytest                                   # unitarias: saldos, reglas, validaciones, fechas
```

Las pruebas de integración ejercitan cada router contra la base real. Crean usuarios temporales y los eliminan al terminar:

```powershell
$env:RUN_INTEGRATION=1; pytest           # PowerShell
```

```bash
RUN_INTEGRATION=1 pytest                 # macOS/Linux
```

En el frontend, el *build* verifica los tipos en modo estricto:

```bash
cd frontend
npm run build
npm run lint
```

## Seguridad

- **Autenticación.** Cada petición trae un JWT de Supabase. El backend verifica la firma con las llaves públicas del proyecto (JWKS) y comprueba emisor, audiencia y rol.
- **Aislamiento por usuario.** Cada consulta filtra por `user_id` de forma explícita. Además, cada transacción corre con el rol `authenticated` y los claims del usuario, así que las políticas RLS de Postgres funcionan como segunda barrera.
- **Mínimo privilegio.** El rol `anon` no tiene permisos sobre las tablas. Las categorías son de solo lectura.
- **Secretos.** No hay credenciales en el código: la configuración sensible se lee de variables de entorno.

Si encuentras un problema de seguridad, repórtalo en privado al autor en lugar de abrir un *issue* público.

## Licencia

© 2026 Luis Moreno. Todos los derechos reservados. El código se publica como referencia: para usarlo, copiarlo o redistribuirlo hace falta el permiso del autor.

<p align="right"><a href="#readme-top">Volver arriba ↑</a></p>
