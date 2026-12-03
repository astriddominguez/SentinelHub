# 🛡️ SentinelHub

**Gestor de alertas de seguridad**: un backend que recibe eventos de seguridad, detecta comportamientos sospechosos mediante reglas y genera alertas que un equipo de analistas revisa y gestiona. Es una versión simplificada de lo que hace un SOC (centro de operaciones de seguridad).

Proyecto backend con Python, FastAPI, PostgreSQL, MongoDB y Redis.

---

## Índice

1. [Objetivos](#objetivos)
2. [Normas del proyecto](#normas-del-proyecto)
3. [Tecnologías](#tecnologías)
4. [Arquitectura](#arquitectura)
5. [Estructura de carpetas](#estructura-de-carpetas)
6. [Modelo de datos (punto de partida)](#modelo-de-datos-punto-de-partida)
7. [Fase 1: base](#fase-1-base)
8. [Fase 2: detección](#fase-2-detección)
9. [Fase 3: gestión](#fase-3-gestión)
10. [Fase 4: producción y rendimiento](#fase-4-producción-y-rendimiento)
11. [Definición de terminado](#definición-de-terminado)
12. [Recursos](#recursos)

---

## Objetivos

El proyecto cubre:

- Uso combinado de una base de datos relacional y una no relacional, cada una para lo que mejor hace.
- Autenticación (JWT) y autorización por roles.
- Diseño de base de datos, migraciones e índices.
- Tareas en segundo plano, caché y rate limiting.
- Testing, CI/CD y buenas prácticas de seguridad.
- Contenedores con Docker y Docker Compose.

---

## Normas del proyecto

- **Sin IA**: Copilot desactivado (`"chat.disableAIFeatures": true` en VS Code).
- Dudas: primero la **documentación oficial**, después buscadores y foros.
- Si te atascas, **intenta 20 minutos** antes de buscar la solución.
- **Diseña antes de programar**: al empezar cada fase, dibuja en papel o en drawDB las tablas y los endpoints.
- **Commits con Conventional Commits** (`feat:`, `fix:`, `test:`, `docs:`...).
- Apunta en `docs/decisiones.md` cada decisión importante y **por qué** la tomaste.

---

## Tecnologías

| Pieza | Para qué |
|---|---|
| **Python 3.12+** y **uv** | Lenguaje y gestión de entorno y dependencias |
| **FastAPI** | La API |
| **PostgreSQL** + **SQLAlchemy** + **Alembic** | Usuarios, alertas, incidentes y auditoría (datos estructurados y relacionados) |
| **MongoDB** (PyMongo o Motor) | Eventos en bruto (muchos, con formatos distintos, sin relaciones) |
| **Redis** | Contadores para detectar ataques y rate limiting |
| **Docker** + **Docker Compose** | Levantar todo con un comando |
| **pytest**, **factory_boy**, **Faker** | Tests y datos de prueba |
| **Ruff**, **mypy**, **pre-commit** | Calidad de código |
| **GitHub Actions** | CI |

---

## Arquitectura

```
                 ┌──────────────────┐
  Eventos  ───►  │   API FastAPI    │  ◄───  Analistas (JWT + roles)
 (script con     └────────┬─────────┘
   Faker)                 │
          ┌───────────────┼────────────────┐
          ▼               ▼                ▼
   ┌────────────┐  ┌────────────┐   ┌─────────────┐
   │  MongoDB   │  │   Redis    │   │ PostgreSQL  │
   │  eventos   │  │ contadores │   │ usuarios,   │
   │  en bruto  │  │ rate limit │   │ alertas,    │
   └────────────┘  └────────────┘   │ incidentes, │
          ▲               ▲         │ auditoría   │
          │               │         └─────────────┘
          │      ┌────────┴────────┐       ▲
          └──────│ Motor de reglas │───────┘
                 │ (segundo plano) │
                 └─────────────────┘
```

### Por qué dos bases de datos

| | MongoDB (eventos) | PostgreSQL (alertas) |
|---|---|---|
| Volumen | Muy alto | Moderado |
| Estructura | Variable según el tipo de evento | Fija |
| Relaciones | Ninguna | Usuarios ↔ alertas ↔ incidentes |
| Operación típica | Insertar mucho, consultar por fecha | Actualizar estados, filtrar, auditar |
| Necesita transacciones | No | Sí |

---

## Estructura de carpetas

```
sentinelhub/
├── app/
│   ├── main.py
│   ├── config.py              # variables de entorno (pydantic-settings)
│   ├── api/
│   │   ├── auth.py
│   │   ├── users.py
│   │   ├── events.py
│   │   ├── alerts.py
│   │   └── incidents.py
│   ├── core/
│   │   ├── security.py        # hash de contraseñas, JWT
│   │   └── permissions.py     # roles
│   ├── db/
│   │   ├── postgres.py
│   │   ├── mongo.py
│   │   └── redis.py
│   ├── models/                # modelos SQLAlchemy
│   ├── schemas/               # modelos Pydantic (contrato de la API)
│   ├── services/              # lógica de negocio
│   └── rules/                 # reglas de detección
├── migrations/                # Alembic
├── scripts/
│   └── generar_eventos.py     # eventos falsos con Faker
├── tests/
├── docs/
│   └── decisiones.md
├── .github/workflows/ci.yml
├── .pre-commit-config.yaml
├── compose.yaml
├── Dockerfile
├── pyproject.toml
└── README.md
```

---

## Modelo de datos (punto de partida)

Es solo una base: revísala y mejórala antes de programar.

### PostgreSQL

**users**
| Campo | Tipo | Notas |
|---|---|---|
| id | int | PK |
| email | varchar | único |
| password_hash | varchar | argon2 |
| role | enum | `admin`, `analyst`, `viewer` |
| is_active | bool | |
| created_at | timestamp | |

**alerts**
| Campo | Tipo | Notas |
|---|---|---|
| id | int | PK |
| rule | varchar | regla que la generó |
| severity | enum | `low`, `medium`, `high`, `critical` |
| status | enum | `new`, `in_review`, `resolved`, `false_positive` |
| subject | varchar | usuario o IP afectada |
| event_ids | array | referencias a eventos de MongoDB |
| assigned_to | int | FK → users (opcional) |
| incident_id | int | FK → incidents (opcional) |
| created_at / updated_at | timestamp | |

**incidents**
| Campo | Tipo | Notas |
|---|---|---|
| id | int | PK |
| title | varchar | |
| description | text | |
| status | enum | `open`, `closed` |
| created_by | int | FK → users |
| created_at | timestamp | |

**audit_log**
| Campo | Tipo | Notas |
|---|---|---|
| id | int | PK |
| user_id | int | FK → users |
| action | varchar | p. ej. `alert.status_changed` |
| entity / entity_id | varchar / int | qué se modificó |
| old_value / new_value | jsonb | |
| created_at | timestamp | |

### MongoDB

Colección **events** (ejemplo de documento):

```json
{
  "_id": "...",
  "type": "login_failed",
  "timestamp": "2026-12-03T10:15:00Z",
  "user": "jgarcia",
  "source_ip": "203.0.113.45",
  "country": "ES",
  "details": { "reason": "wrong_password", "user_agent": "..." }
}
```

Tipos de evento sugeridos: `login_success`, `login_failed`, `permission_changed`, `file_access`, `password_reset`.

---

## Fase 1: base

**Duración orientativa: 2-3 semanas**

### Tareas

- [ ] Crear el proyecto con uv (o con tu plantilla de Copier/Cookiecutter).
- [ ] Configurar Ruff, mypy, pytest y pre-commit.
- [ ] `compose.yaml` con la API, PostgreSQL, MongoDB y Redis.
- [ ] Configuración con variables de entorno (`pydantic-settings` + `.env`).
- [ ] Modelo `users` y primera migración con Alembic.
- [ ] Registro y login. Contraseñas con **argon2**.
- [ ] Tokens **JWT** de acceso con caducidad.
- [ ] Roles `admin`, `analyst` y `viewer`, con una dependencia de FastAPI que compruebe permisos.
- [ ] `POST /events`: recibe un evento, lo valida con Pydantic y lo guarda en MongoDB.
- [ ] `GET /events`: lista eventos con filtros por tipo, usuario y fechas.
- [ ] Script `generar_eventos.py` que envía eventos falsos a la API.
- [ ] CI en GitHub Actions: Ruff, mypy y pytest.

### Criterios de aceptación

- `docker compose up` levanta todo sin errores.
- Un `viewer` no puede crear usuarios: la API devuelve `403`.
- Sin token, los endpoints protegidos devuelven `401`.
- Un evento con formato incorrecto devuelve `422`.
- Las contraseñas nunca aparecen en respuestas ni en logs.

---

## Fase 2: detección

**Duración orientativa: 2-3 semanas**

### Tareas

- [ ] Modelo `alerts` y su migración.
- [ ] Motor de reglas: cada regla es una clase o función independiente en `app/rules/`.
- [ ] La detección se ejecuta **en segundo plano**, para que `POST /events` responda rápido (empieza con `BackgroundTasks` de FastAPI).
- [ ] Regla **fuerza bruta**: más de 5 `login_failed` del mismo usuario en 60 segundos → alerta `high`. Usa contadores en **Redis** con caducidad (`INCR` + `EXPIRE`).
- [ ] Regla **acceso inusual**: `login_success` desde un país distinto al habitual del usuario → alerta `medium`.
- [ ] Regla **escalada de privilegios**: `permission_changed` que otorga rol de admin → alerta `critical`.
- [ ] Evitar duplicados: no crear la misma alerta varias veces para el mismo ataque.
- [ ] Tests de cada regla, con casos que deben y que no deben disparar la alerta.

### Criterios de aceptación

- Enviar 6 logins fallidos seguidos genera **una sola** alerta de fuerza bruta.
- Enviar 5 no genera ninguna.
- Añadir una regla nueva no obliga a modificar las existentes.

---

## Fase 3: gestión

**Duración orientativa: 2 semanas**

### Tareas

- [ ] `GET /alerts` con filtros (estado, severidad, fechas, asignada a) y **paginación**.
- [ ] `PATCH /alerts/{id}`: cambiar estado y asignar analista.
- [ ] Validar el flujo de estados: `new → in_review → resolved | false_positive`. Una alerta resuelta no vuelve a `new`.
- [ ] Modelo `incidents`: crear incidentes y agrupar alertas en ellos.
- [ ] **Auditoría**: cada cambio en alertas e incidentes se registra en `audit_log`.
- [ ] La auditoría no se puede modificar ni borrar desde la API.
- [ ] `GET /audit` solo para `admin`.

### Criterios de aceptación

- Un `viewer` puede ver alertas, pero no cambiarlas.
- Un cambio de estado no válido devuelve `409` o `422` con un mensaje claro.
- Cada cambio de estado deja una entrada en `audit_log` con el valor anterior y el nuevo.
- El cambio de estado y su registro de auditoría se guardan en **la misma transacción**.

---

## Fase 4: producción y rendimiento

**Duración orientativa: 2 semanas**

### Tareas

- [ ] **Rate limiting** con Redis (por ejemplo, 100 peticiones por minuto y usuario). Responde `429` al superarlo.
- [ ] **Índices** en PostgreSQL para las consultas más usadas. Compara antes y después con `EXPLAIN ANALYZE` y apunta los resultados en `docs/decisiones.md`.
- [ ] Índices en MongoDB para las búsquedas de eventos (por `timestamp`, `user`, `type`).
- [ ] Logs estructurados en JSON.
- [ ] Endpoint `/health` que compruebe la conexión con las tres bases de datos.
- [ ] Escaneo de seguridad en el CI: **bandit** (código) y **pip-audit** (dependencias).
- [ ] Dockerfile multi-stage con **usuario no root**.
- [ ] Cobertura de tests de al menos el **80 %** (`pytest --cov`).
- [ ] Documentación con **MkDocs** + **mkdocstrings**.
- [ ] README completo (ver abajo).

### Criterios de aceptación

- El CI falla si baja la cobertura o si hay vulnerabilidades conocidas.
- La imagen de Docker no se ejecuta como root.
- Puedes explicar con datos qué índices añadiste y cuánto mejoraron las consultas.

---

## Definición de terminado

El proyecto está terminado cuando:

- [ ] Se levanta entero con `docker compose up`.
- [ ] El CI está en verde.
- [ ] Cobertura ≥ 80 %.
- [ ] La API está documentada en `/docs` (Swagger).
- [ ] El **README** incluye:
  - Qué es el proyecto y qué problema resuelve.
  - Diagrama de arquitectura.
  - Cómo ejecutarlo en local.
  - **Por qué** se usa PostgreSQL para unas cosas y MongoDB para otras.
  - Decisiones de diseño y alternativas que descartaste.
  - Qué mejorarías con más tiempo.
- [ ] Sabes explicar en voz alta, sin mirar el código, cómo funciona cada parte.

---

## Recursos

- FastAPI: https://fastapi.tiangolo.com
- SQLAlchemy: https://docs.sqlalchemy.org
- Alembic: https://alembic.sqlalchemy.org
- PyMongo: https://pymongo.readthedocs.io
- Redis (comandos): https://redis.io/docs/latest/commands/
- pytest: https://docs.pytest.org
- Docker Compose: https://docs.docker.com/compose/
- OWASP API Security Top 10: https://owasp.org/API-Security/
- DevDocs (documentación sin conexión): https://devdocs.io

### Herramientas para visualizar

- **DBeaver**: PostgreSQL
- **MongoDB Compass**: MongoDB
- **Redis Insight**: Redis
- **drawDB** o **dbdiagram.io**: diseñar el modelo de datos
