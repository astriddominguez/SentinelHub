# 🛡️ SentinelHub

**Gestor de alertas de seguridad**: un backend que recibe eventos de seguridad, detecta comportamientos sospechosos mediante reglas y genera alertas que un equipo de analistas revisa y gestiona. Es una versión simplificada de lo que hace un SOC (centro de operaciones de seguridad).

Proyecto backend con Python, FastAPI, PostgreSQL, MongoDB y Redis, siguiendo **Clean Architecture** y **Domain-Driven Design (DDD)**.

## Índice

- [Estado del proyecto](#estado-del-proyecto)
- [Tecnologías](#tecnologías)
- [Requisitos previos](#requisitos-previos)
- [Puesta en marcha](#puesta-en-marcha)
- [Tests y calidad](#tests-y-calidad)
- [Estructura del proyecto](#estructura-del-proyecto)
- [Documentación](#documentación)
- [Desarrollo](#desarrollo)
- [Licencia](#licencia)

## Estado del proyecto

| Módulo | Qué hace | Estado |
|---|---|---|
| `authentication` | Login, renovación de sesión y logout | ✅ |
| `user` | Registro de usuarios y perfil (`/me`) | ✅ |
| `key` | Gestión de API keys (solo admin) | ✅ |
| `events` | Registro y consulta de eventos de seguridad (MongoDB) | ✅ |
| `notification` / `websocket` | Notificaciones y entrega en tiempo real | ✅ |
| `health` | Estado del servicio y de las migraciones | ✅ |
| `alert` | Alertas generadas a partir de los eventos | ⏳ |
| `incident` | Incidentes que agrupan alertas | ⏳ |
| `audit` | Registro de auditoría de los cambios | ⏳ |
| `detection` | Reglas que detectan ataques y crean alertas | ⏳ |

El detalle de cada módulo está en [docs/arquitectura.md](docs/arquitectura.md#módulos) y los objetivos de cada fase en [docs/RETO.md](docs/RETO.md).

## Tecnologías

| Tecnología | Uso |
|---|---|
| **FastAPI** + **Pydantic** | API HTTP y validación de datos |
| **PostgreSQL** + **SQLAlchemy** + **Alembic** | Usuarios, sesiones, API keys, alertas, incidentes y auditoría |
| **MongoDB** (pymongo) | Eventos de seguridad |
| **Redis** | Caché de sesiones y API keys |
| **uv** | Dependencias y entornos virtuales |
| **pytest** + **testcontainers** | Tests unitarios, de integración y de endpoints |
| **Ruff** + **mypy** | Estilo, formato y tipos |
| **Docker Compose** | Bases de datos y herramientas de administración en local |

## Requisitos previos

- [uv](https://docs.astral.sh/uv/): gestor de dependencias y entornos. Todo el proyecto se ejecuta con él.

  ```bash
  # Linux / macOS
  curl -LsSf https://astral.sh/uv/install.sh | sh
  ```

  Otras plataformas: [guía de instalación de uv](https://docs.astral.sh/uv/getting-started/installation/).
- Python 3.12: si no lo tienes, `uv` lo instala automáticamente (versión fijada en `.python-version`).
- [Docker](https://docs.docker.com/get-docker/) y Docker Compose: para PostgreSQL, Redis y MongoDB, y para los tests de integración.
- `make` (opcional): atajos para los comandos habituales (`make help` los lista). Junto a cada `make` se indica el comando equivalente.

> No hace falta instalar PostgreSQL, Redis ni MongoDB en tu máquina: los levanta Docker Compose.

## Puesta en marcha

**1. Clonar el repositorio**

```bash
git clone <url-del-repositorio>
cd SentinelHub
```

**2. Configurar las variables de entorno**

```bash
cp .env.example .env
```

Rellena todos los valores de `.env`. Algunas pistas:

- Las variables `*_HASH_FINGERPRINT` deben ser una clave hexadecimal: genérala con `uv run python scripts/generate_secret.py`.
- Con `JWT_AUTO_GENERATE_KEYS=true`, las claves de los JWT se crean solas en `JWT_KEYS_DIR` la primera vez que arranca la aplicación.
- Las variables `MONGODB_USERNAME` / `MONGODB_PASSWORD` crean el usuario de la aplicación en MongoDB la primera vez que se levanta su contenedor.

**3. Instalar las dependencias**

```bash
make install        # ≡ uv sync --all-extras --dev && uv run pre-commit install
```

**4. Levantar PostgreSQL, Redis y MongoDB**

```bash
make dependencies-up-silent   # ≡ docker compose up -d database cache mongodb
```

Opcionalmente, `make admin-tools` arranca pgAdmin y RedisInsight (puertos `PGADMIN_PORT` y `REDISINSIGHT_PORT` de tu `.env`).

**5. Arrancar la API**

```bash
make dev            # ≡ uv run uvicorn app.app:app --reload
```

Al arrancar, la aplicación comprueba las conexiones y aplica las migraciones pendientes de PostgreSQL.

**6. Abrir la documentación interactiva**

- Swagger: <http://localhost:8000/docs>
- ReDoc: <http://localhost:8000/redoc>

> `make dev` usa el puerto por defecto de uvicorn (8000). Si arrancas la API en Docker con `make start`, se publica en el puerto `APPLICATION_PORT` de tu `.env`.

> [!WARNING]
> Abre la API con el mismo host que `COOKIES_DOMAIN` (en desarrollo, `localhost`). Si entras por `http://127.0.0.1:8000/docs`, el login responde 200, pero las peticiones siguientes fallan con `401 Authentication cookies doest not exist`.
>
> **Por qué pasa:** la API no devuelve el token en el cuerpo de la respuesta, sino en cookies HttpOnly que crea con `Domain=<COOKIES_DOMAIN>`. Para el navegador, `localhost` y `127.0.0.1` son sitios distintos aunque apunten a la misma máquina. Por eso, si la página está en `127.0.0.1`, rechaza las cookies de `localhost`: no las guarda y no las envía en las peticiones siguientes.

## Tests y calidad

```bash
make test           # ≡ uv run pytest
make lint           # ≡ uv run ruff check .
make format-check   # ≡ uv run ruff format --check .
make typecheck      # ≡ uv run mypy .
make check          # todo lo anterior, en el mismo orden que el CI
```

- Los tests de integración usan **testcontainers**: arrancan contenedores temporales de PostgreSQL y MongoDB, así que **Docker debe estar en marcha**.
- El CI ([.github/workflows/ci.yml](.github/workflows/ci.yml)) ejecuta estas comprobaciones en cada *push* y *pull request* a `main`. Pásalas en local antes de subir.

## Estructura del proyecto

```text
.
├── app/
│   ├── app.py            Punto de entrada: crea la app FastAPI y registra los routers
│   ├── core/             Infraestructura transversal: settings, seguridad, BD, Mongo, Redis, middlewares
│   └── modules/          Un módulo DDD por dominio (domain / application / infrastructure / presentation)
├── test/                 Tests, con la misma estructura que app/
├── migrations/           Migraciones de Alembic (PostgreSQL)
├── docker/               Configuración de los contenedores (usuario de la aplicación en MongoDB)
├── docs/                 Enunciado, arquitectura y referencia de la plantilla original
├── scripts/              Utilidades de desarrollo (crear módulos, generar secretos, probar WebSocket)
├── secrets/              Claves de los JWT (no se suben al repositorio)
├── .github/workflows/    CI: mypy, ruff y pytest en cada push/PR a main
├── docker-compose.yaml   API, PostgreSQL, Redis, MongoDB y herramientas de administración
├── Dockerfile            Imagen de la API
├── Makefile              Atajos de los comandos habituales (make help)
├── pyproject.toml        Dependencias y configuración de ruff, mypy y pytest
├── uv.lock               Versiones exactas de las dependencias
├── .env.example          Plantilla de variables de entorno → copiar a .env
└── .env.test             Variables usadas por los tests
```

## Documentación

| Documento | Contenido |
|---|---|
| [docs/arquitectura.md](docs/arquitectura.md) | Capas DDD, módulos, `app/core/`, recorrido de una petición, almacenamiento, seguridad y tests |
| [docs/RETO.md](docs/RETO.md) | Enunciado del proyecto: objetivos, normas y fases |
| [docs/TEMPLATE.md](docs/TEMPLATE.md) | Documentación de la plantilla original sobre la que se construyó el proyecto |
| `/docs` (con la API arrancada) | Referencia de todos los endpoints, con ejemplos |

## Desarrollo

### Crear un módulo

```bash
make module name=<nombre>
```

Genera la carpeta del módulo con sus cuatro capas. Después hay que registrar su router en `app/app.py` y, si tiene endpoints protegidos, añadir sus rutas a las listas de permisos de `app/core/settings.py` (ver [Seguridad y permisos](docs/arquitectura.md#seguridad-y-permisos)).

### Migraciones (PostgreSQL)

```bash
make migration m="descripción del cambio"   # genera una migración a partir de los modelos
make migrate                                # aplica las pendientes (también se aplican al arrancar)
make downgrade                              # revierte la última
make migration-status                       # muestra la versión actual
```

Cuando añadas un modelo de SQLAlchemy, impórtalo en `app/core/models.py` para que Alembic lo detecte.

### Gestionar dependencias

- Añadir una dependencia: `uv add <paquete>`
- Añadir una dependencia solo de desarrollo (tests, linters): `uv add --dev <paquete>`
- Eliminar una dependencia: `uv remove <paquete>`

Haz commit de `pyproject.toml` **y** `uv.lock` juntos: el CI instala con `uv sync --locked` y falla si el lock no coincide con `pyproject.toml`.

### Ramas y commits

- Ramas por tipo de cambio: `feat/...`, `fix/...`, `docs/...`, `chore/...` (`make branch-help`).
- Mensajes con [Conventional Commits](https://www.conventionalcommits.org/es/): `feat(events): ...`, `fix: ...`, `docs: ...` (`make commit-help`).
- Los *hooks* de pre-commit (instalados con `make install`) revisan el código antes de cada commit.

## Licencia

Distribuido bajo licencia MIT. Ver [LICENSE](LICENSE).
