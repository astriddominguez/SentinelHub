# Arquitectura de SentinelHub

## Índice

1. [Visión general](#visión-general)
2. [Estructura de un módulo (DDD)](#estructura-de-un-módulo-ddd)
3. [Módulos](#módulos)
4. [Núcleo: `app/core/`](#núcleo-appcore)
5. [Recorrido de una petición](#recorrido-de-una-petición)
6. [Almacenamiento de datos](#almacenamiento-de-datos)
7. [Seguridad y permisos](#seguridad-y-permisos)
8. [Tests](#tests)

---

## Visión general

SentinelHub es el backend de un gestor de alertas de seguridad: recibe **eventos de seguridad** (inicios de sesión fallidos, accesos a archivos, cambios de privilegios...), y su objetivo es detectar comportamientos sospechosos mediante reglas y generar **alertas** que un equipo de analistas revisa y gestiona. Es una versión simplificada de lo que hace un SOC (centro de operaciones de seguridad). El enunciado completo está en [RETO.md](RETO.md).

**Piezas principales:**

```text
                ┌──────────────────────────┐
  Cliente ────▶ │  API FastAPI (app/)      │
                └──┬──────────┬──────────┬─┘
                   │          │          │
            ┌──────▼───┐ ┌────▼────┐ ┌───▼────┐
            │PostgreSQL│ │ MongoDB │ │ Redis  │
            └──────────┘ └─────────┘ └────────┘
          usuarios, sesiones,  eventos de   caché de
          API keys, alertas... seguridad    sesiones y keys
```

**Por qué Clean Architecture y DDD.** El código se organiza por **dominios** (módulos: eventos, usuarios, API keys...) y, dentro de cada uno, por **capas** con responsabilidades separadas. La lógica de negocio no depende de FastAPI ni de la base de datos concreta. Esto permite:

- **Cambiar la infraestructura sin tocar el negocio:** por ejemplo, los eventos se guardan en MongoDB y el resto en PostgreSQL, sin que los casos de uso lo sepan.
- **Probar cada capa por separado:** los casos de uso se prueban con repositorios simulados (*mocks*), sin base de datos.
- **Encontrar las cosas rápido:** todos los módulos tienen la misma estructura.

## Estructura de un módulo (DDD)

Cada módulo de `app/modules/` tiene las mismas cuatro capas:

```text
app/modules/<módulo>/
├── domain/           Qué es el negocio: entidades y reglas
├── application/      Qué se puede hacer: casos de uso e interfaces
├── infrastructure/   Cómo se guarda: repositorios, modelos, cachés
└── presentation/     Cómo se expone: endpoints HTTP
```

**Regla de dependencias:** cada capa solo depende de las capas más internas. El dominio no conoce a nadie; la aplicación conoce el dominio; infraestructura y presentación conocen a las dos anteriores.

```text
presentation ──▶ application ──▶ domain
infrastructure ─▶ application ──▶ domain
```

La aplicación no depende de la infraestructura: define una **interfaz** (`IEventRepository`) y la infraestructura la implementa (`MongoEventRepository`). Qué implementación se usa se decide en `presentation/dependencies.py`. Esto es la **inversión de dependencias**.

Ejemplo con el módulo `events`:

### Domain

Entidades y reglas del negocio, en Python puro: no importa FastAPI, ni Pydantic, ni drivers de bases de datos.

| Archivo | Contenido |
|---|---|
| [domain/entities.py](../app/modules/events/domain/entities.py) | `Event` (un evento de seguridad) y `EventList` (una página de eventos y el total). `Event` valida sus propias reglas al crearse: IP válida, fecha con zona horaria, país de 2 letras, usuario no vacío. |
| [domain/enums.py](../app/modules/events/domain/enums.py) | `EventType`: los tipos de evento permitidos. |
| [domain/value_objects.py](../app/modules/events/domain/value_objects.py) | *Value objects* del módulo. En `events` está vacío: sus valores (IP, país...) se validan dentro de la propia entidad `Event`. |

**Entidad vs. *value object*.** Una **entidad** tiene identidad propia: dos eventos con los mismos datos siguen siendo eventos distintos porque tienen `id` distinto. Un ***value object*** no tiene identidad, se define solo por su valor y se valida al crearse: dos `Email("ana@x.com")` son el mismo email. Sirven para no repetir validaciones: por ejemplo, `shared` define `Email`, `Name` y `Phone` en [shared/domain/value_objects.py](../app/modules/shared/domain/value_objects.py), y cualquier entidad que los use (como `User`) los recibe ya validados.

Si una regla del dominio no se cumple, la entidad lanza `DomainErrors`, que las capas superiores convierten en un error HTTP.

### Application

Los **casos de uso**: qué operaciones ofrece el módulo y en qué orden se hacen las cosas.

| Archivo | Contenido |
|---|---|
| [application/interfaces.py](../app/modules/events/application/interfaces.py) | `IEventRepository`: qué operaciones de almacenamiento necesita el módulo (crear, buscar por id, buscar con filtros), sin decir cómo se hacen. |
| [application/use_cases.py](../app/modules/events/application/use_cases.py) | `EventUseCases` con `create`, `get_by_id` y `get_all`. Aplica las reglas de la operación (por ejemplo, rechazar un rango de fechas invertido) y llama al repositorio. |
| [application/mappers.py](../app/modules/events/application/mappers.py) | Conversiones entre representaciones: petición HTTP ↔ entidad y entidad ↔ documento de MongoDB. |
| [application/exceptions.py](../app/modules/events/application/exceptions.py) | Errores del módulo, cada uno con su código HTTP: `EventIdNotFoundException` (404), `EventInvalidDateRangeException` (422) y `EventException` (500). |

### Infrastructure

Cómo se guardan los datos de verdad.

| Archivo | Contenido |
|---|---|
| [infrastructure/repositories.py](../app/modules/events/infrastructure/repositories.py) | `MongoEventRepository`: implementa `IEventRepository` sobre una colección de MongoDB. |

Los módulos que usan PostgreSQL tienen además `models.py` (tablas de SQLAlchemy) y, si cachean, `caches.py` (Redis).

### Presentation

La entrada HTTP: valida lo que llega, llama al caso de uso y da forma a la respuesta.

| Archivo | Contenido |
|---|---|
| [presentation/schemas.py](../app/modules/events/presentation/schemas.py) | Modelos Pydantic de entrada y salida (`CreateRequest`, `GetResponse`...) y los filtros de consulta (`EventFilterParams`). Validan el formato antes de llegar al dominio. |
| [presentation/routers.py](../app/modules/events/presentation/routers.py) | Los endpoints. Cada uno sigue el mismo patrón: mapper → caso de uso → mapper. |
| [presentation/dependencies.py](../app/modules/events/presentation/dependencies.py) | Construye las dependencias: colección de Mongo → `MongoEventRepository` → `EventUseCases`. |
| [presentation/docs.py](../app/modules/events/presentation/docs.py) | Configuración del router (prefijo, etiqueta) y documentación OpenAPI de cada endpoint: códigos de respuesta y ejemplos que se ven en Swagger. |

## Módulos

| Módulo | Para qué sirve | Persistencia | Estado |
|---|---|---|---|
| `shared` | Tipos base que usan todos los módulos: excepciones, enums (roles, mensajes), value objects (`Email`, `Phone`...), paginación y el formato estándar de respuesta. No tiene endpoints. | — | ✅ |
| `authentication` | Login, renovación del token (*refresh*) y logout. | PostgreSQL + Redis | ✅ |
| `user` | Registro de usuarios y consulta del usuario actual (`/me`). | PostgreSQL | ✅ |
| `key` | Gestión de API keys: crear, listar, consultar, editar, rotar y revocar. Solo administradores. | PostgreSQL + Redis | ✅ |
| `events` | Registro y consulta de eventos de seguridad. | MongoDB | ✅ |
| `alert` | Alertas generadas a partir de los eventos: listar con filtros y paginación, consultar, cambiar el estado (flujo validado en la entidad) y asignar analista. Cada cambio se audita en la misma transacción. | PostgreSQL | ✅ |
| `detection` | Motor de reglas (fuerza bruta, acceso inusual, escalada de privilegios) que evalúa cada evento en segundo plano y crea alertas sin duplicados. No tiene endpoints. | Redis (contadores) + PostgreSQL | ✅ |
| `incident` | Incidentes que agrupan alertas: crear (agrupando alertas, con auditoría y un solo commit), listar y consultar. Los viewers solo pueden leer. | PostgreSQL | ✅ |
| `audit` | Registro de auditoría de los cambios en alertas e incidentes. Solo inserción y lectura; la consulta (`GET /audit`) es solo para admin. | PostgreSQL | ✅ |
| `notification` | Notificaciones por usuario: listar y marcar como leídas. | PostgreSQL | ✅ |
| `websocket` | Conexión en tiempo real para enviar notificaciones. | — (en memoria) | ✅ |
| `health` | Estado del servicio, redirección a la documentación y versión de las migraciones. | PostgreSQL | ✅ |

## Núcleo: `app/core/`

Código transversal que usan todos los módulos: configuración, conexiones a las bases de datos, seguridad y procesamiento común de las peticiones.

### `settings.py`

Centraliza toda la configuración de la aplicación. La clase `Settings` (Pydantic Settings) lee las variables del archivo `.env`, las valida y las convierte a su tipo (`int`, `bool`, listas, enums...). Al final del archivo se crea una única instancia, `settings`, que el resto del código importa.

**Cuándo se ejecuta:** una sola vez, al importar el módulo. Si falta una variable obligatoria o tiene un valor inválido, la aplicación **no arranca** y Pydantic indica qué variable falla. Así los errores de configuración aparecen al principio y no en mitad de una petición.

**Grupos de variables** (cada grupo comparte prefijo en `.env`):

| Grupo | Para qué sirve |
|---|---|
| `APPLICATION_*` | Datos de la API que aparecen en Swagger (título, descripción, versión, contacto), entorno (`development`, `homolog` o `production`), puerto, URL pública, *timeout* de conexión y prefijo de las tablas de PostgreSQL. |
| `API_KEY_*` | Cómo se generan las API keys: prefijo visible, bytes aleatorios (entropía) y "huella" que se usa al calcular su hash. |
| `AUTH_*` | Nombres y descripciones de los esquemas de autenticación (token y API key) que muestra Swagger. |
| `COOKIES_*` | Nombre y ruta de las cookies del *access token*, del *refresh token* y del dispositivo; dominio y política `SameSite` (`lax`, `strict` o `none`). |
| `JWT_*` | Emisor y audiencia de los tokens, duración del *access* (minutos) y del *refresh* (días), y las rutas y contraseñas de los dos pares de claves: uno para **firmar** los tokens y otro para **cifrarlos**. |
| `LOGS_*` | Nombre, ruta y nivel de los logs, longitud del identificador de cada petición y estilo de colores en consola. |
| `NGROK_AUTH_TOKEN` | Opcional. Si tiene valor, en desarrollo se expone la API con una URL pública de ngrok. |
| `POSTGRESQL_*` | Conexión a PostgreSQL. |
| `REDIS_*` | Conexión a Redis y comportamiento de la caché: duración de las entradas (TTL), prefijo y versión de las claves, y si se vacía al arrancar. |
| `MONGODB_*` | Conexión a MongoDB (donde se guardan los eventos). |
| `SECURITY_*` | CORS (orígenes, cabeceras y métodos permitidos) y dominios de email aceptados (los valida el value object `Email` de `shared`). |

**Además de leer variables, `Settings`:**

- **Valida y limpia valores:** quita las comillas que rodean un valor en `.env` y comprueba que `APPLICATION_ENVIRONMENT` y `COOKIES_SAME_SITE` tienen un valor permitido.
- **Calcula valores derivados**, a partir de otras variables:
  - Las URLs de conexión a PostgreSQL (síncrona para Alembic y asíncrona para la app) y a Redis.
  - El *namespace* de Redis (prefijo + versión): subir `REDIS_CACHE_VERSION` invalida toda la caché anterior.
  - La duración de las cookies, igual a la de los tokens que contienen.
- **Gestiona las claves de los JWT:** si `JWT_AUTO_GENERATE_KEYS` está activo y no existen, las genera al arrancar en `JWT_KEYS_DIR` (Ed25519 para firmar, X25519 para cifrar), protegidas con contraseña. Después las carga desde esos archivos.
- **Define las reglas de acceso por ruta:** qué endpoints y métodos puede usar cada perfil (`SECURITY_NO_AUTH_PATHS`, `SECURITY_VIEWER_ALLOWED_PATHS`, `SECURITY_ANALYST_ALLOWED_PATHS`, `SECURITY_ADMIN_ALLOWED_PATHS` y `SECURITY_API_KEY_ALLOWED_PATHS`). Cada rol hereda las rutas del anterior. Ver [Seguridad y permisos](#seguridad-y-permisos).

> Las variables y sus valores de ejemplo están en `.env.example`. Los tests usan `.env.test`.

### `resources.py`

Controla el **ciclo de vida** de la aplicación: qué se prepara antes de atender la primera petición y qué se cierra al apagarla. Define el `lifespan` que se pasa a FastAPI en `app/app.py`; FastAPI ejecuta `startup` al arrancar el servidor y `shutdown` al pararlo.

**Al arrancar (`startup`)**, en este orden:

| Paso | Qué hace |
|---|---|
| 1. Logs | Configura loguru (`init_loguru`). Va primero para que todo lo demás quede registrado. |
| 2. Entorno de desarrollo | Solo si `APPLICATION_ENVIRONMENT` es `development`: muestra un aviso, abre un túnel de ngrok si hay `NGROK_AUTH_TOKEN` y sirve la carpeta `scripts/` en `/devtools`. |
| 3. PostgreSQL | Comprueba la conexión (síncrona y asíncrona) con un `SELECT 1`. |
| 4. MongoDB | Crea el cliente y comprueba la conexión con un `ping`. |
| 5. Redis | Crea el cliente de caché. Si `REDIS_FLUSH_ON_STARTUP` está activo, vacía las claves del proyecto. |
| 6. Migraciones | Aplica con Alembic las migraciones pendientes de PostgreSQL. Si la base de datos está vacía, las aplica todas. |
| 7. WebSocket | Crea el gestor de conexiones WebSocket y lo guarda en `app.state`. |

Si cualquier paso falla, el error se registra y se relanza: **la aplicación no arranca**. Es preferible a que arranque y falle después, en mitad de una petición, porque una base de datos no está disponible.

**Al apagar (`shutdown`):** cierra los clientes de MongoDB, Redis y PostgreSQL para liberar las conexiones. Cada uno se cierra por separado: si falla uno, se intentan cerrar igualmente los demás y después se relanza el error.

**Por qué los clientes se crean aquí y no al importar el código:**

- Importar un módulo no abre conexiones. Así, los tests pueden importar la aplicación sin tener las bases de datos levantadas. Por ejemplo, los tests de endpoints usan `TestClient(app)` sin `with`, que no ejecuta el `lifespan`.
- Si una base de datos no responde, el error aparece una sola vez, al arrancar, con un mensaje claro.
- Las conexiones se cierran de forma ordenada al parar el servidor.

**Las migraciones se aplican solas al arrancar.** No hace falta ejecutar `alembic upgrade` a mano: basta con arrancar la aplicación.

### `database.py` y `migrations.py`

**`database.py`** configura la conexión a PostgreSQL con SQLAlchemy. Crea dos motores:

| Motor | Uso |
|---|---|
| Síncrono (`pg_engine`) | Migraciones de Alembic y comprobaciones al arrancar. |
| Asíncrono (`pg_async_engine`) | Las peticiones de la API. |

Los repositorios reciben una sesión con la dependencia `get_async_session`, que abre una sesión por petición, hace **commit** si todo va bien y **rollback** si hay un error. Así cada petición es una transacción completa o no se aplica nada. Todas las conexiones trabajan en **UTC**.

**`migrations.py`** contiene `init_alembic_management`, que se ejecuta al arrancar: si la base de datos está vacía aplica todas las migraciones, y si no, compara la versión actual con la última y aplica las pendientes. Las migraciones están en `migrations/`.

### `models.py`

Registro de todos los modelos de SQLAlchemy (las tablas de PostgreSQL). Importarlo hace que todas las tablas queden registradas en `Base.metadata`, y así Alembic y los tests ven siempre el mismo esquema. **Cuando un módulo añade un modelo, hay que importarlo aquí.**

### `mongo.py`

Gestiona el cliente de MongoDB.

- **Ciclo de vida:** el cliente se crea en el arranque (`init_mongo_client`, que comprueba la conexión con un `ping`) y se cierra al apagar. Si se intenta usar antes de inicializarlo, lanza un error claro.
- **Uso desde los módulos:** los repositorios reciben la base de datos con la dependencia `get_mongo_database`, que además convierte los errores de MongoDB en un error estándar de la API.
- **Usuario con mínimos privilegios:** la API se conecta con un usuario que solo puede leer y escribir en su propia base de datos, nunca con el usuario *root*. Ese usuario lo crea [docker/mongodb/init-app-user.js](../docker/mongodb/init-app-user.js) la primera vez que arranca el contenedor.
- **Fechas con zona horaria:** el cliente usa `tz_aware=True`, así las fechas que se leen vienen en UTC y no "sin zona".
- **`MongoDocument`:** alias de tipo (`dict[str, Any]`) para los documentos.

### `cache.py`

Gestiona la conexión a Redis, que se usa como **caché**, nunca como almacén principal.

- Un único *pool* de conexiones compartido. Los módulos lo reciben con la dependencia `get_cache_session`.
- Al arrancar se comprueba la conexión (`ping`). Si `REDIS_FLUSH_ON_STARTUP` está activo, se borran solo las claves del proyecto (las que empiezan por `REDIS_KEY_PREFIX`), no toda la base de Redis.

**Patrón *cache-aside*** (lo aplican los `caches.py` de cada módulo): se lee primero de Redis; si no está, se lee de PostgreSQL y se guarda en Redis **después** de enviar la respuesta (con `BackgroundTasks`), para no retrasarla. Si Redis falla, la aplicación sigue funcionando contra PostgreSQL.

**Claves versionadas:** todas las claves cuelgan del *namespace* `REDIS_KEY_PREFIX:vREDIS_CACHE_VERSION`. Si cambia el formato de lo que se guarda, basta con subir la versión: las claves antiguas dejan de leerse y caducan solas.

### `security.py`

Reúne todo lo relacionado con credenciales: cómo se crean, cómo se guardan y cómo se comprueban en cada petición. Los endpoints no llaman a estas funciones directamente; las usan como dependencias de FastAPI (`Depends(authenticate_analyst)`, etc.). El flujo completo está en [Seguridad y permisos](#seguridad-y-permisos).

| Bloque | Funciones | Qué hace |
|---|---|---|
| Contraseñas | `hash_password`, `verify_password` | Guarda solo el hash de la contraseña (Argon2, vía pwdlib) y lo compara al hacer login. |
| Tokens JWT | `generate_tokens`, `decode_nested_access_token`, `decode_nested_refresh_token` | Crea y valida el *access token* (corta duración) y el *refresh token* (larga duración). |
| Huellas de tokens | `hash_tokens` | En la base de datos se guarda un HMAC-SHA256 del identificador del token (`jti`), nunca el token. |
| API keys | `generate_api_key`, `verify_api_key`, `authenticate_api_key` | Credenciales para sistemas en lugar de personas. Se guarda solo su HMAC y los 4 últimos caracteres. |
| Autenticación de usuarios | `authenticate_user`, `authenticate_analyst`, `authenticate_admin`, `no_authentication` | Dependencias que protegen los endpoints: identifican al usuario y comprueban si puede usar la ruta. |
| Casos especiales | `authenticate_refresh`, `authenticate_logout`, `authenticate_websocket` | Renovar el token, cerrar sesión y abrir una conexión WebSocket. |

**Tokens anidados.** Cada token tiene dos capas, una dentro de otra:

```text
JWE: cifrado (X25519)    → nadie puede leer su contenido
 └── JWS: firmado (Ed25519) → nadie puede modificarlo sin que se detecte
      └── claims: usuario, email, rol, identificador (jti), caducidad...
```

Un JWT normal solo va firmado, y cualquiera puede decodificarlo y leer el email o el rol. Al cifrarlo además, el contenido queda oculto incluso para el propio cliente. Los dos pares de claves los gestiona `settings.py`.

**Decisiones de seguridad:**

- **No se guarda ningún secreto en claro:** ni contraseñas, ni tokens, ni API keys. Si alguien obtiene la base de datos, no consigue credenciales utilizables.
- **Los tokens viajan en cookies**, no en la cabecera `Authorization`, junto con una cookie que identifica el dispositivo.
- **La sesión está ligada al dispositivo:** cada petición comprueba que el usuario, el navegador (*user-agent*) y el dispositivo coinciden con los de la sesión guardada, y que no ha sido revocada. Un token robado no sirve desde otra máquina.
- **El rol del token se contrasta con el de la base de datos.** Si no coinciden, el token se rechaza.
- **Las sesiones y las API keys se buscan primero en Redis** y, si no están, en PostgreSQL (*cache-aside*). Así no se consulta la base de datos en cada petición.
- **Las API keys se comparan en tiempo constante** (`hmac.compare_digest`), para que no se puedan adivinar midiendo cuánto tarda la respuesta.

> `security.py` está en `core/` pero importa entidades, excepciones y repositorios de los módulos `authentication` y `key`. Es una excepción a la regla de que `core/` no depende de los módulos: la seguridad necesita conocer usuarios, sesiones y API keys.

### `middleware.py`

Los middlewares procesan **todas** las peticiones antes y después de llegar al endpoint. Se registran en `app/app.py` y se ejecutan en este orden:

```text
petición  → DeviceId → LogRequest → ResponseFormatting → CORS → endpoint
respuesta ← DeviceId ← LogRequest ← ResponseFormatting ← CORS ← endpoint
```

| Middleware | Qué hace |
|---|---|
| `DeviceIdMiddleware` | Si el navegador no tiene la cookie de dispositivo, genera un identificador y la crea (`HttpOnly`, y `Secure` fuera de desarrollo). La seguridad la usa para ligar la sesión al dispositivo. |
| `LogRequestMiddleware` | Asigna un identificador a cada petición y registra la petición y su respuesta (método, ruta, estado, tiempo...). Añade las cabeceras `X-Request-Id` y `X-Processed-Time`. |
| `ResponseFormattingMiddleware` | Envuelve todas las respuestas JSON en el formato estándar (ver abajo). No toca `/docs`, `/redoc` ni `/openapi.json`. |
| `CORSMiddleware` | De FastAPI. Controla desde qué orígenes web se puede llamar a la API (`SECURITY_ALLOW_*`). |

**Formato estándar de respuesta.** Los endpoints devuelven solo sus datos, y `ResponseFormattingMiddleware` los envuelve:

```json
{
  "code": 201,
  "method": "POST",
  "path": "/api/v1/event/",
  "timestamp": "2026-12-10T09:15:42Z",
  "details": {
    "message": "Resource created successfully",
    "data": { "id": "…", "timestamp": "…" }
  }
}
```

Así todas las respuestas, correctas o de error, tienen la misma forma.

### `exception_handler.py`

Convierte las excepciones en respuestas HTTP con el formato estándar. Se registran en `app/app.py`:

| Handler | Cuándo actúa | Respuesta |
|---|---|---|
| `validation_exception_handler` | FastAPI/Pydantic rechaza la petición (campo que falta, tipo incorrecto...). | 422, con el error de cada campo en `data`. |
| `http_exception_handler` | Se lanza una `StandardException` (todas las excepciones del proyecto heredan de ella) o una `HTTPException`. | El código de la excepción, con su mensaje y sus datos. |
| `internal_exception_handler` | Cualquier otro error no controlado. | 500, sin detalles internos. |

Por eso los casos de uso y los routers solo tienen que **lanzar la excepción adecuada** (por ejemplo, `EventIdNotFoundException`) y no construyen respuestas de error. En conexiones WebSocket, los handlers rechazan la conexión en lugar de devolver JSON.

### `logging.py`

Configura **loguru** al arrancar (`init_loguru`). Cada línea de log se escribe en formato **JSON** (con nivel, fecha, mensaje y datos extra), coloreado en la consola. Gracias a `LogRequestMiddleware`, todos los logs de una misma petición llevan su `request_id`, así se puede seguir una petición de principio a fin.

## Recorrido de una petición

Ejemplo: un analista registra un evento con `POST /api/v1/event/`.

```text
Cliente
  → middlewares (dispositivo, log, formato, CORS)
  → router                     presentation/routers.py · create
  → autenticación              authenticate_analyst + reglas de settings.py
  → validación                 CreateRequest (Pydantic)
  → mapper                     create_entity_mapper → Event (valida reglas de dominio)
  → caso de uso                EventUseCases.create
  → repositorio                MongoEventRepository.create → entity_document_mapper
  → MongoDB
  ← mapper                     entity_create_mapper → CreateEventResponse
  ← respuesta 201              envuelta por ResponseFormattingMiddleware
```

**Paso a paso:**

1. **Middlewares.** Se asegura la cookie de dispositivo y se asigna un identificador a la petición para los logs.
2. **Autenticación.** FastAPI resuelve las dependencias del endpoint. `authenticate_analyst` lee las cookies, descifra y valida el token, comprueba la sesión (Redis o PostgreSQL), que el rol sea al menos *analyst* y que la ruta esté en su lista de `settings.py`.
3. **Validación.** Pydantic convierte el JSON en un `CreateRequest`: comprueba el tipo de evento, el formato del usuario, la IP, el país y los límites de `details`.
4. **Mapper de entrada.** `create_entity_mapper` crea la entidad `Event`, que genera su `id` y su `timestamp` y comprueba las reglas del dominio.
5. **Caso de uso.** `EventUseCases.create` pide al repositorio que guarde el evento.
6. **Repositorio.** Convierte la entidad en documento y la inserta en la colección `events` de MongoDB.
7. **Respuesta.** El router convierte el evento en `CreateEventResponse` (`id` + `timestamp`) y el middleware lo envuelve en el formato estándar con código 201.

**Qué pasa cuando algo falla:**

| Situación | Dónde se detecta | Respuesta |
|---|---|---|
| Faltan las cookies, o el token es inválido o ha caducado | `_resolve_access_token_authentication` | 401 |
| El usuario es *viewer*, o la ruta no está permitida para su rol | `authenticate_analyst` | 403 |
| Datos con formato inválido | Pydantic (`CreateRequest`, `EventFilterParams`) | 422 |
| Fecha de inicio posterior a la de fin (`GET /`) | `EventUseCases.get_all` | 422 |
| El evento no existe (`GET /{id}`) | `EventUseCases.get_by_id` | 404 |
| Error inesperado (por ejemplo, MongoDB no responde) | `except Exception` del caso de uso o del router | 500 |

En todos los casos la respuesta tiene el formato estándar, gracias a `exception_handler.py`.

## Almacenamiento de datos

| Almacén | Qué guarda | Por qué este almacén |
|---|---|---|
| PostgreSQL | Usuarios, sesiones y tokens, API keys, notificaciones, alertas, incidentes y auditoría. | Datos relacionados entre sí (un usuario tiene sesiones, una alerta pertenece a un incidente), con estructura fija y que necesitan transacciones e integridad referencial. |
| MongoDB | Eventos de seguridad. | Los eventos llegan en gran volumen, casi nunca se modifican y su campo `details` tiene una estructura distinta según el tipo de evento. Un documento JSON encaja mejor que una tabla con columnas fijas. |
| Redis | Caché de sesiones y de API keys. | Se consultan en **cada** petición autenticada. Leerlas de memoria evita una consulta a PostgreSQL por petición. Si Redis se pierde, no se pierde nada: los datos están en PostgreSQL. |

**Documento de un evento en MongoDB** (colección `events`):

```json
{
  "_id": "3f2504e0-4f89-11d3-9a0c-0305e82c3301",
  "type": "login_failed",
  "timestamp": ISODate("2026-12-10T09:15:42.123Z"),
  "user": "jdoe",
  "source_ip": "203.0.113.42",
  "country": "ES",
  "details": { "reason": "invalid_password", "attempt": 3 }
}
```

- **`_id` es el UUID de la entidad, guardado como texto.** El cliente de MongoDB no tiene configurada la representación de UUID, así que no puede guardarlos en su formato nativo.
- **Las fechas se guardan con precisión de milisegundos**, que es lo que admite BSON. El mapper trunca los microsegundos antes de guardar para que la entidad devuelta coincida con la guardada.
- **`user` es la cuenta afectada por el evento**, no quien lo registra.
- **Índices:** pendientes de crear sobre `timestamp`, `type` y `user`, que son los campos por los que se filtra y ordena.

## Seguridad y permisos

### Autenticación

**Inicio de sesión** (`POST /api/v1/authentication/login/`):

1. El usuario envía email y contraseña. Se comprueba la contraseña contra su hash (Argon2).
2. Se generan el *access token* y el *refresh token* (cifrados y firmados) y se guarda la sesión en PostgreSQL: huellas de los tokens, dispositivo y navegador.
3. Los tokens se devuelven en **cookies `HttpOnly`**, que el JavaScript del navegador no puede leer.

**En cada petición** a un endpoint protegido:

1. Se leen las cookies del *access token* y del dispositivo. Si falta alguna → 401.
2. Se descifra el token, se verifica la firma y se comprueba que no ha caducado → si no, 401.
3. Se busca la sesión (primero en Redis, luego en PostgreSQL) y se comprueba que no está revocada y que el usuario, el navegador y el dispositivo coinciden → si no, 401.
4. Se comprueba que el rol del token coincide con el de la base de datos.
5. Se comprueban el rol y la ruta (ver [Roles](#roles)) → si no, 403.

**Renovación y cierre:** cuando el *access token* caduca, el cliente llama a `PATCH /api/v1/authentication/refresh/` con el *refresh token* y obtiene tokens nuevos. `DELETE /api/v1/authentication/logout/` revoca la sesión.

### Roles

| Rol | Qué puede hacer |
|---|---|
| `viewer` | Consultar su usuario (`/me`), renovar la sesión y ver y marcar sus notificaciones. Es el rol de los usuarios recién registrados. |
| `analyst` | Todo lo de *viewer* y, además, registrar y consultar eventos de seguridad. |
| `admin` | Todo lo de *analyst* y, además, gestionar API keys y consultar la versión de las migraciones. |

Algunas rutas no necesitan sesión: login, logout, registro de usuario, `/health` y la conexión WebSocket (que se autentica por su cuenta).

**Cada petición pasa dos comprobaciones**, y hay que superar las dos:

| Comprobación | Dónde | Qué mira |
|---|---|---|
| 1. Rol mínimo | La dependencia del endpoint: `authenticate_user`, `authenticate_analyst` o `authenticate_admin`. | Que el rol del usuario sea suficiente. Por ejemplo, `authenticate_analyst` rechaza a los *viewer*. |
| 2. Ruta permitida | Las listas `SECURITY_*_ALLOWED_PATHS` de `settings.py`. | Que la combinación de ruta y método esté en la lista de su rol. |

Las listas se heredan: la de *analyst* incluye la de *viewer*, y la de *admin* incluye la de *analyst*. **Al crear un endpoint protegido hay que añadir su ruta a la lista del rol correspondiente**, con y sin barra final; si no, responde 403 incluso al rol correcto.

### API keys

Son credenciales para **sistemas** (scripts, integraciones), no para personas. Las crean los administradores desde el módulo `key`. Se envían en una cabecera y se validan con `authenticate_api_key`, que comprueba que la key existe, está activa y no ha caducado.

Ahora mismo **ningún endpoint acepta API keys**: `SECURITY_API_KEY_ALLOWED_PATHS` está vacío. Para habilitar un endpoint, hay que usar `authenticate_api_key` en él y añadir su ruta a esa lista.

## Tests

Los tests están en `test/` y siguen la misma estructura que el código:

```text
test/
├── conftest.py      Configuración común: carga .env.test y arranca PostgreSQL con testcontainers
├── factories.py     Funciones para crear datos de prueba
├── core/            Tests de app/core (base de datos, MongoDB, arranque)
└── modules/         Un directorio por módulo
```

**Tipos de tests** (con `events` como ejemplo):

| Tipo | Qué prueba | Cómo | Ejemplo |
|---|---|---|---|
| Unitarios | Entidades, schemas, mappers y casos de uso, por separado. | Sin bases de datos; los repositorios se sustituyen por *mocks*. | `test_entities.py`, `test_schemas.py`, `test_mappers.py`, `test_use_cases.py` |
| Integración | Que los repositorios funcionan contra una base de datos real. | **testcontainers** arranca un contenedor de PostgreSQL o MongoDB para los tests. Necesita Docker. | `test_repositories.py` |
| Endpoints | El recorrido HTTP completo: validación, permisos y códigos de respuesta. | `TestClient` de FastAPI con los casos de uso sustituidos por *mocks*. No ejecuta el `lifespan`, así que no necesita bases de datos. | `test_routers.py` |

**Ejecutarlos:**

```bash
uv run pytest                        # todos
uv run pytest test/modules/events    # solo un módulo
```

**Integración continua.** En cada *push* y *pull request* a `main`, [GitHub Actions](../.github/workflows/ci.yml) instala las dependencias y ejecuta:

1. `mypy` — comprobación de tipos.
2. `ruff check` — errores y estilo.
3. `ruff format --check` — formato.
4. `pytest` — todos los tests.

Si alguno falla, la PR no debería mergearse. Conviene pasarlos en local antes de subir: `make typecheck`, `make lint`, `make format-check` y `uv run pytest`.
