# 🛡️ SentinelHub

**Gestor de alertas de seguridad**: un backend que recibe eventos de seguridad, detecta comportamientos sospechosos mediante reglas y genera alertas que un equipo de analistas revisa y gestiona. Es una versión simplificada de lo que hace un SOC (centro de operaciones de seguridad).

Proyecto backend con Python, FastAPI, PostgreSQL, MongoDB y Redis, siguiendo **Clean Architecture** y **Domain-Driven Design (DDD)**.

---

## Índice

1. [Objetivos](#objetivos)
2. [Normas del proyecto](#normas-del-proyecto)
3. [Tecnologías](#tecnologías)
4. [Arquitectura](#arquitectura)
5. [Arquitectura DDD](#arquitectura-ddd)
6. [Estructura de carpetas](#estructura-de-carpetas)
7. [Modelo de datos (punto de partida)](#modelo-de-datos-punto-de-partida)
8. [Fase 1: base](#fase-1-base)
9. [Fase 2: detección](#fase-2-detección)
10. [Fase 3: gestión](#fase-3-gestión)
11. [Fase 4: producción y rendimiento](#fase-4-producción-y-rendimiento)
12. [Definición de terminado](#definición-de-terminado)
13. [Recursos](#recursos)

---

## Objetivos

El proyecto cubre:

- Uso combinado de una base de datos relacional y una no relacional, cada una para lo que mejor hace.
- Diseño por capas con **DDD**: el dominio no depende de frameworks ni de bases de datos.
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
- **Diseña antes de programar**: al empezar cada fase, dibuja en papel o en drawDB las tablas, los endpoints y **qué módulo y qué capa** se ocupa de cada cosa.
- **Commits con Conventional Commits** (`feat:`, `fix:`, `test:`, `docs:`...).
- Apunta en `docs/decisiones.md` cada decisión importante y **por qué** la tomaste.
- **Respeta las capas**: si una clase de `domain` necesita importar FastAPI, SQLAlchemy, PyMongo o Redis, está en la capa equivocada.

---

## Tecnologías

| Pieza | Para qué |
|---|---|
| **Python 3.12+** y **uv** | Lenguaje y gestión de entorno y dependencias |
| **FastAPI** | La API (capa de presentación) |
| **PostgreSQL** + **SQLAlchemy** + **Alembic** | Usuarios, alertas, incidentes y auditoría (datos estructurados y relacionados) |
| **MongoDB** (PyMongo con `AsyncMongoClient`) | Eventos en bruto (muchos, con formatos distintos, sin relaciones) |
| **Redis** | Contadores para detectar ataques, caché y rate limiting |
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

Gracias a DDD, **el dominio no sabe en qué base de datos se guarda cada cosa**: solo conoce interfaces (`IEventRepository`, `IAlertRepository`...). Cambiar MongoDB por otra base de datos solo afecta a la capa `infrastructure` del módulo.

---

## Arquitectura DDD

El código se organiza en **módulos** (uno por concepto del negocio: eventos, alertas, incidentes...) y cada módulo tiene **cuatro capas**:

```
        ┌──────────────────────────────────────────┐
        │ presentation   routers, schemas Pydantic,│
        │                dependencias de FastAPI   │
        └───────────────────┬──────────────────────┘
                            ▼
        ┌──────────────────────────────────────────┐
        │ application    casos de uso, interfaces  │
        │                (puertos), mappers        │
        └───────────────────┬──────────────────────┘
                            ▼
        ┌──────────────────────────────────────────┐
        │ domain         entidades, value objects, │
        │                enums, reglas de negocio  │
        └──────────────────────────────────────────┘
                            ▲
        ┌───────────────────┴──────────────────────┐
        │ infrastructure repositorios (SQLAlchemy, │
        │                PyMongo), cachés (Redis)  │
        └──────────────────────────────────────────┘
```

| Capa | Qué contiene | Puede importar |
|---|---|---|
| `domain` | Entidades, value objects, enums y reglas de negocio puras. Ejemplo: `Alert.change_status()` valida el flujo de estados. | Solo Python estándar y otros elementos de `domain` |
| `application` | Casos de uso (`CreateEventUseCase`...), interfaces/puertos (`IEventRepository`...), mappers y excepciones de aplicación. | `domain` |
| `infrastructure` | Implementaciones de las interfaces: `MongoEventRepository`, `PostgresAlertRepository`, `RedisEventCounter`... y modelos de SQLAlchemy. | `domain`, `application`, librerías externas |
| `presentation` | Routers de FastAPI, schemas Pydantic (contrato de la API), docs y dependencias que **montan** el caso de uso con su repositorio. | `application`, `infrastructure` (solo para inyectar dependencias) |

**Reglas clave:**

- **Regla de dependencia**: las flechas solo apuntan hacia `domain`. El dominio no importa nada de las otras capas.
- **Inversión de dependencias**: los casos de uso trabajan con interfaces (`IEventRepository`), nunca con PyMongo o SQLAlchemy directamente. La implementación concreta se inyecta desde `presentation/dependencies.py`.
- **Entidades ≠ modelos de base de datos ≠ schemas de la API**: una alerta es una entidad en `domain`, un modelo SQLAlchemy en `infrastructure` y uno o varios schemas Pydantic en `presentation`. Los mappers convierten entre ellos.
- **Entre módulos**, la comunicación va por la capa `application` (un caso de uso o una interfaz de otro módulo), nunca accediendo a la `infrastructure` de otro módulo.
- **`app/core`** contiene la infraestructura compartida que no es de ningún módulo: configuración, conexiones a PostgreSQL, MongoDB y Redis, seguridad, middlewares, logging y ciclo de vida (`lifespan`).

---

## Estructura de carpetas

```
sentinelhub/
├── app/
│   ├── app.py                     # crea la app FastAPI y registra routers
│   ├── core/                      # infraestructura compartida
│   │   ├── settings.py            # variables de entorno (pydantic-settings)
│   │   ├── database.py            # conexión PostgreSQL (SQLAlchemy)
│   │   ├── mongo.py               # conexión MongoDB (AsyncMongoClient)
│   │   ├── cache.py               # conexión Redis
│   │   ├── security.py            # hash de contraseñas, JWT, roles
│   │   ├── middleware.py
│   │   ├── logging.py
│   │   └── resources.py           # lifespan: abre y cierra conexiones
│   └── modules/
│       ├── shared/                # piezas comunes a todos los módulos
│       ├── authentication/        # login, refresh, logout
│       ├── user/                  # usuarios y roles
│       ├── event/                 # eventos en bruto (MongoDB)
│       │   ├── domain/
│       │   │   ├── entities.py        # Event
│       │   │   ├── enums.py           # EventType
│       │   │   └── value_objects.py   # IpAddress, CountryCode...
│       │   ├── application/
│       │   │   ├── interfaces.py      # IEventRepository
│       │   │   ├── use_cases.py       # CreateEvent, ListEvents
│       │   │   ├── mappers.py
│       │   │   └── exceptions.py
│       │   ├── infrastructure/
│       │   │   └── repositories.py    # MongoEventRepository (+ índices)
│       │   └── presentation/
│       │       ├── routers.py         # POST /events, GET /events
│       │       ├── schemas.py         # EventCreate, EventResponse
│       │       ├── dependencies.py    # inyecta MongoEventRepository
│       │       └── docs.py
│       ├── detection/             # motor de reglas
│       │   ├── domain/
│       │   │   └── rules/             # una clase por regla
│       │   ├── application/           # caso de uso "evaluar evento", puertos
│       │   └── infrastructure/        # contadores en Redis
│       ├── alert/                 # alertas (PostgreSQL)
│       ├── incident/              # incidentes (PostgreSQL)
│       ├── audit/                 # registro de auditoría (PostgreSQL)
│       └── health/                # /health
├── migrations/                    # Alembic
├── docker/
│   └── mongodb/
│       └── init-app-user.js       # crea el usuario de la app en MongoDB
├── scripts/
│   └── generar_eventos.py         # eventos falsos con Faker
├── secrets/keys/                  # claves JWT (fuera de git)
├── test/                          # misma estructura que app/
│   ├── core/
│   └── modules/
├── docs/
│   └── decisiones.md
├── .github/workflows/ci.yml
├── .pre-commit-config.yaml
├── docker-compose.yaml
├── Dockerfile
├── pyproject.toml
└── README.md
```

Cada módulo de negocio (`alert`, `incident`, `audit`...) sigue las mismas cuatro capas que `event`.

---

## Modelo de datos (punto de partida)

Es solo una base: revísala y mejórala antes de programar.

Recuerda: estas tablas y documentos son la **persistencia** (capa `infrastructure`). Las **entidades de dominio** se diseñan primero, a partir del negocio, y pueden no coincidir campo por campo.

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

Tipos de evento sugeridos (enum `EventType` en `event/domain/enums.py`): `login_success`, `login_failed`, `permission_changed`, `file_access`, `password_reset`.

---

## Fase 1: base

**Duración orientativa: 2-3 semanas**

### Tareas

- [ ] Crear el proyecto con uv (o con tu plantilla de Copier/Cookiecutter) con la estructura de módulos y capas.
- [ ] Configurar Ruff, mypy, pytest y pre-commit.
- [ ] `docker-compose.yaml` con la API, PostgreSQL, MongoDB y Redis, cada servicio con `healthcheck`.
- [ ] Configuración con variables de entorno (`pydantic-settings` + `.env`) en `app/core/settings.py`.
- [ ] Conexiones en `app/core/` (`database.py`, `mongo.py`, `cache.py`), abiertas y cerradas en el `lifespan`.
- [ ] MongoDB con un **usuario propio de la app** con permisos mínimos (`readWrite` solo sobre su base de datos); el usuario root no lo usa la API.
- [ ] Módulo `user`: entidad `User`, modelo `users` y primera migración con Alembic.
- [ ] Módulo `authentication`: registro y login. Contraseñas con **argon2**.
- [ ] Tokens **JWT** de acceso con caducidad.
- [ ] Roles `admin`, `analyst` y `viewer`, con una dependencia de FastAPI que compruebe permisos.
- [ ] Módulo `event` con sus cuatro capas:
  - `domain`: entidad `Event` y enum `EventType`.
  - `application`: interfaz `IEventRepository` y casos de uso `CreateEvent` y `ListEvents`.
  - `infrastructure`: `MongoEventRepository`, que implementa `IEventRepository`.
  - `presentation`: `POST /events` (valida con Pydantic y guarda en MongoDB) y `GET /events` (filtros por tipo, usuario y fechas).
- [ ] Script `generar_eventos.py` que envía eventos falsos a la API.
- [ ] CI en GitHub Actions: Ruff, mypy y pytest.

### Criterios de aceptación

- `docker compose up` levanta todo sin errores.
- Un `viewer` no puede crear usuarios: la API devuelve `403`.
- Sin token, los endpoints protegidos devuelven `401`.
- Un evento con formato incorrecto devuelve `422`.
- Las contraseñas nunca aparecen en respuestas ni en logs.
- Los casos de uso de `event` se pueden testear con un **repositorio falso en memoria**, sin MongoDB.
- Ningún archivo de `domain/` importa FastAPI, SQLAlchemy, PyMongo ni Redis.

---

## Fase 2: detección

**Duración orientativa: 2-3 semanas**

### Tareas

- [ ] Módulo `alert`: entidad `Alert`, interfaz `IAlertRepository`, modelo `alerts` y su migración.
- [ ] Módulo `detection` (motor de reglas):
  - Cada regla es una clase independiente en `detection/domain/rules/` que cumple una interfaz común (por ejemplo, `DetectionRule.evaluate(...)`).
  - Las reglas son **lógica de dominio pura**: no leen Redis ni la base de datos. Los datos que necesitan (número de intentos, país habitual...) se los pasa el caso de uso, que los obtiene mediante interfaces de `application`.
  - El caso de uso `EvaluateEvent` ejecuta las reglas y crea las alertas a través de la capa `application` del módulo `alert`.
- [ ] La detección se ejecuta **en segundo plano**, para que `POST /events` responda rápido (empieza con `BackgroundTasks` de FastAPI).
- [ ] Regla **fuerza bruta**: más de 5 `login_failed` del mismo usuario en 60 segundos → alerta `high`. El contador vive en **Redis** con caducidad (`INCR` + `EXPIRE`), detrás de una interfaz (`IEventCounter`) implementada en `detection/infrastructure/`.
- [ ] Regla **acceso inusual**: `login_success` desde un país distinto al habitual del usuario → alerta `medium`.
- [ ] Regla **escalada de privilegios**: `permission_changed` que otorga rol de admin → alerta `critical`.
- [ ] Evitar duplicados: no crear la misma alerta varias veces para el mismo ataque.
- [ ] Tests unitarios de cada regla (sin Redis ni bases de datos), con casos que deben y que no deben disparar la alerta.

### Criterios de aceptación

- Enviar 6 logins fallidos seguidos genera **una sola** alerta de fuerza bruta.
- Enviar 5 no genera ninguna.
- Añadir una regla nueva no obliga a modificar las existentes (principio abierto/cerrado).
- Las reglas se testean sin levantar Docker.

---

## Fase 3: gestión

**Duración orientativa: 2 semanas**

### Tareas

- [ ] `GET /alerts` con filtros (estado, severidad, fechas, asignada a) y **paginación**.
- [ ] `PATCH /alerts/{id}`: cambiar estado y asignar analista.
- [ ] Validar el flujo de estados **en la entidad de dominio** (`Alert.change_status()`): `new → in_review → resolved | false_positive`. Una alerta resuelta no vuelve a `new`. Un cambio no válido lanza una excepción de dominio que `presentation` traduce a `409` o `422`.
- [ ] Módulo `incident`: crear incidentes y agrupar alertas en ellos.
- [ ] Módulo `audit`: cada cambio en alertas e incidentes se registra en `audit_log`.
- [ ] La auditoría no se puede modificar ni borrar desde la API (la interfaz `IAuditRepository` solo tiene operaciones de inserción y lectura).
- [ ] `GET /audit` solo para `admin`.

### Criterios de aceptación

- Un `viewer` puede ver alertas, pero no cambiarlas.
- Un cambio de estado no válido devuelve `409` o `422` con un mensaje claro.
- Cada cambio de estado deja una entrada en `audit_log` con el valor anterior y el nuevo.
- El cambio de estado y su registro de auditoría se guardan en **la misma transacción**, controlada por el caso de uso (no por el router).
- El flujo de estados se testea con tests unitarios de la entidad `Alert`, sin base de datos.

---

## Fase 4: producción y rendimiento

**Duración orientativa: 2 semanas**

### Tareas

- [ ] **Rate limiting** con Redis (por ejemplo, 100 peticiones por minuto y usuario), como middleware en `app/core/`. Responde `429` al superarlo.
- [ ] **Índices** en PostgreSQL para las consultas más usadas. Compara antes y después con `EXPLAIN ANALYZE` y apunta los resultados en `docs/decisiones.md`.
- [ ] Índices en MongoDB para las búsquedas de eventos (por `timestamp`, `user`, `type`), creados por `MongoEventRepository` en `event/infrastructure/`.
- [ ] Logs estructurados en JSON.
- [ ] Endpoint `/health` (módulo `health`) que compruebe la conexión con las tres bases de datos.
- [ ] Escaneo de seguridad en el CI: **bandit** (código) y **pip-audit** (dependencias).
- [ ] Dockerfile multi-stage con **usuario no root**.
- [ ] Cobertura de tests de al menos el **80 %** (`pytest --cov`).
- [ ] Comprobar automáticamente la regla de dependencia entre capas (por ejemplo, con **import-linter**) en el CI.
- [ ] Documentación con **MkDocs** + **mkdocstrings**.
- [ ] README completo (ver abajo).

### Criterios de aceptación

- El CI falla si baja la cobertura, si hay vulnerabilidades conocidas o si una capa importa otra que no debe.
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
  - Diagrama de arquitectura y de capas DDD.
  - Cómo ejecutarlo en local.
  - **Por qué** se usa PostgreSQL para unas cosas y MongoDB para otras.
  - **Por qué** DDD: qué ganas separando dominio, aplicación, infraestructura y presentación.
  - Decisiones de diseño y alternativas que descartaste.
  - Qué mejorarías con más tiempo.
- [ ] Sabes explicar en voz alta, sin mirar el código, cómo funciona cada parte y **por qué cada clase está en su capa**.

---

## Recursos

- FastAPI: https://fastapi.tiangolo.com
- SQLAlchemy: https://docs.sqlalchemy.org
- Alembic: https://alembic.sqlalchemy.org
- PyMongo (async): https://pymongo.readthedocs.io
- Redis (comandos): https://redis.io/docs/latest/commands/
- pytest: https://docs.pytest.org
- Docker Compose: https://docs.docker.com/compose/
- OWASP API Security Top 10: https://owasp.org/API-Security/
- DevDocs (documentación sin conexión): https://devdocs.io

### DDD y arquitectura

- *Architecture Patterns with Python* (Cosmic Python), gratis online: https://www.cosmicpython.com — repositorios, unidad de trabajo e inversión de dependencias en Python.
- *Domain-Driven Design*, Eric Evans (el libro original).
- *Implementing Domain-Driven Design*, Vaughn Vernon.
- import-linter (reglas entre capas): https://import-linter.readthedocs.io

### Herramientas para visualizar

- **DBeaver**: PostgreSQL
- **MongoDB Compass**: MongoDB
- **Redis Insight**: Redis
- **drawDB** o **dbdiagram.io**: diseñar el modelo de datos
