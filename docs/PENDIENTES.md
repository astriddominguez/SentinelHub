# Pendientes: Fase 3 (gestión)

> Situación a **31/12/2026**. Rama `feat/alerts-incidents-audit`.
> Lista de trabajo personal: bórrala al cerrar la fase y abrir el PR.

## Hecho

| Qué | Dónde |
|---|---|
| `GET /alerts` y `GET /alerts/{id}` con filtros, paginación y acceso para viewers | módulo `alert` (todas las capas) + tests |
| `Alert.change_status()`: flujo de estados validado en la entidad | `alert/domain/entities.py` + `test/modules/alert/test_entities.py` |
| Entidad `AuditLog` (frozen) y enums `AuditAction`, `AuditEntity` | `audit/domain/` + `test/modules/audit/test_entities.py` |
| `IAuditRepository`: solo `create` y `get_filtered` | `audit/application/interfaces.py` |
| Mappers entidad ↔ modelo y `AuditException` | `audit/application/mappers.py`, `exceptions.py` |
| `PostgresAuditRepository` y sus tests (paso 1) | `audit/infrastructure/repositories.py` + `test/modules/audit/test_repositories.py` |
| `PATCH /alerts/{id}`: cambiar estado y asignar, con auditoría y Unit of Work (paso 2) | módulos `alert` y `shared` + tests |
| `GET /audit`, solo para admin (paso 3) | módulo `audit` (todas las capas) + tests |
| Módulo `incident`: `POST /incident` (crea y agrupa alertas, con auditoría y un solo commit), `GET /incident` y `GET /incident/{id}` (paso 4) | módulo `incident` (todas las capas), `Alert.attach_to_incident`, `AuditAction.ALERT_GROUPED` + tests |

---

## 1. Tests de `PostgresAuditRepository` ✅

**Archivo:** `test/modules/audit/test_repositories.py`. Toma como modelo `test/modules/alert/test_repositories.py`: usa testcontainers y la fixture `async_db_session`.

`user_id` es una FK a `users`. Para los tests que lo rellenan, crea un usuario real con `make_user_async` (en `test/factories.py`).

### `create`
- [x] Devuelve la entrada con `id` y `created_at` rellenos. Así se confirma que el mapper no manda NULL y que PostgreSQL rellena sus valores por defecto.
- [x] Guarda bien todos los campos: `action` y `entity` vuelven como enums, y `old_value` y `new_value` como dict, lista o `None`.
- [x] Acepta `user_id=None`.
- [x] Un `user_id` que no existe en `users` lanza `AuditException` (por la violación de FK).

### `get_filtered`
- [x] Sin filtros devuelve todas las entradas.
- [x] Cada filtro por separado: `user_id`, `action`, `entity`, `entity_id`, `start_date`, `end_date`.
- [x] Varios filtros combinados.
- [x] Orden por `created_at`, `asc` y `desc`. Crea las entradas con `created_at` fijos para que el test sea estable.
- [x] Paginación: `per_page` limita cuántas entradas vienen y `page` mueve el offset.
- [x] Una página más allá del final devuelve `items=[]`, pero el `total` correcto.
- [x] Sin resultados: `items=[]` y `total=0`.

**Commit:** `test(audit): PostgresAuditRepository`

---

## 2. `PATCH /alerts/{id}`: cambiar el estado y asignar analista ✅

Es la tarea central de la fase: aquí se juntan alert y audit.

### Application (`alert/application/`)
- [x] Caso de uso `update` (o `change_status` y `assign`) en `AlertUseCases`:
  1. `get_by_id`. Si no existe → `AlertIdNotFoundException` (404).
  2. Guardar el valor anterior (`old_value`).
  3. Llamar a `alert.change_status(new_status)` y/o cambiar `assigned_to`.
  4. `alert_repository.update(alert)`.
  5. `audit_repository.create(AuditLog(...))`, con `old_value`, `new_value` y el `user_id` del usuario autenticado.
     - Una entrada por cada cambio: `alert.status_changed` y/o `alert.assigned`.
  6. **Un único commit, hecho por el caso de uso** (no por el router ni por los repos). Si falla algo, rollback de todo.
- [x] `IAlertRepository.update` + `PostgresAlertRepository.update` (solo `flush`, nunca `commit`) + el fake `InMemoryAlertRepository.update`.
- [x] El caso de uso recibe `IAuditRepository` por inyección. Para los tests de caso de uso, crea un fake `InMemoryAuditRepository`.
- [x] Decidir cómo controla el commit el caso de uso: con la sesión compartida o con una interfaz tipo Unit of Work. Mira cómo lo hace el template en otros módulos.

### Presentation (`alert/presentation/`)
- [x] Schema `UpdateRequest`: `status` y `assigned_to`, los dos opcionales, pero al menos uno obligatorio.
- [x] Router `PATCH /alerts/{id}`:
  - Requiere estar autenticado.
  - **Viewer → 403.** Esta ruta **no** se añade a `SECURITY_VIEWER_ALLOWED_PATHS`.
  - `InvalidAlertStatusTransition` → **409** con un mensaje claro (estado actual → nuevo). Hay que capturarla **antes** que `DomainError` genérico, que da 400.
- [x] Docs en `docs.py`: ejemplos de 200, 403, 404 y 409.
- [x] `dependencies.py`: inyectar también `PostgresAuditRepository`.

### Tests
- [x] Repo: `update` guarda los cambios.
- [x] Casos de uso:
  - Un cambio válido crea su entrada de auditoría con old/new.
  - Una transición inválida → excepción, y no se crea ninguna entrada.
  - Alerta inexistente → 404.
  - Asignar analista crea `alert.assigned`.
- [x] **Atomicidad:** si `audit_repository.create` falla, el cambio de la alerta **no** se guarda. Es un criterio de aceptación del RETO.
- [x] Router:
  - analyst y admin → 200.
  - viewer → 403.
  - Transición inválida → 409.
  - Id inexistente → 404.
  - Body vacío → 422.

**Commits:** `feat(alert): PATCH /alerts/{id} with audit log` + `test: ...`

---

## 3. `GET /audit`, solo para admin ✅

### Presentation (`audit/presentation/`)
- [x] `schemas.py`:
  - `AuditLogFilterParams`: `user_id`, `action`, `entity`, `entity_id`, `start`, `end`, más la paginación.
  - `GetResponse`.
  - `GetAllResponse` con el campo `audit_logs`.
- [x] Mappers de DTO en `application/mappers.py`: `entity_get_mapper`, `get_all_entity_mapper` y `entities_get_all_mapper`. Se quitaron a propósito hasta que existieran los schemas.
- [x] `docs.py`, `dependencies.py` y `routers.py`. Solo para el **rol admin**: viewer y analyst → 403.
- [x] Registrar `audit_router` en `app/app.py`.

### Application
- [x] `AuditUseCases.get_all`. Si `start > end` → 422 (igual que `AlertInvalidDateRangeException`).

### Tests
- [x] Casos de uso: filtros y rango de fechas inválido.
- [x] Router:
  - admin → 200.
  - viewer y analyst → 403.
  - Los filtros llegan al caso de uso.

**Commits:** `feat(audit): GET /audit for admins` + `test: ...`

---

## 4. Módulo `incident` ✅

- [x] **Domain:** entidad `Incident` (título, descripción, estado, severidad, alertas...) con sus validaciones, y enums.
- [x] **Infrastructure:** modelo y migración Alembic (comprueba si la tabla ya existe), y `PostgresIncidentRepository`.
- [x] **Application:** `IIncidentRepository`, casos de uso, mappers y excepciones.
  - Crear incidente.
  - Agrupar alertas: rellenar `alert.incident_id`.
  - Cada cambio se audita: `incident.created` ya existe. Si añades acciones nuevas (por ejemplo, agrupar alertas), amplía `AuditAction`, en la misma transacción.
- [x] **Presentation:** endpoints (crear, listar, ver, agrupar alertas). Los viewers solo pueden leer.
- [x] Tests en todas las capas.

---

## 5. Limpieza (decisiones pendientes) ✅

- [x] ¿Borrar `AlertUseCases.create` y sus 4 tests? **Decisión: comentado, no borrado** (el método y sus 3 tests; el cuarto test ahora crea la alerta con el repositorio).
- [x] ¿Borrar los archivos vacíos `detection/presentation/routers.py`, `docs.py` y `schemas.py`? **Decisión: se dejan.**

---

## 6. Cerrar la fase

- [x] Marcar las casillas de la Fase 3 en `docs/RETO.md`.
- [x] Repasar los criterios de aceptación del RETO uno a uno (todos cubiertos por tests):
  - Un viewer puede ver alertas, pero no cambiarlas.
  - Una transición inválida da 409 con un mensaje claro.
  - Cada cambio de estado deja una entrada en `audit_log` con el valor anterior y el nuevo.
  - El cambio y su entrada de auditoría se guardan en la misma transacción, controlada por el caso de uso.
  - El flujo de estados se testea sin base de datos.
- [x] Pasar toda la suite de tests, `ruff check` y `ruff format`.
- [x] Actualizar el estado de los módulos en el `README.md` y en `docs/arquitectura.md` (audit e incident pasan a ✅).
- [ ] Abrir el PR de `feat/alerts-incidents-audit` → `main`.
- [ ] Borrar este archivo.
