# Cómo contribuir a SentinelHub

Convenciones para ramas, commits y pull requests.

## Flujo de trabajo

1. Actualiza `main` y crea una rama desde ella:
   ```bash
   git switch main                        # Cambia a la rama main (ya existe: sin -c)
   git pull                               # Descarga los cambios de origin/main y los une a tu main
   git switch -c feat/nombre-del-cambio   # Crea una rama nueva (-c = create) desde main y cambia a ella
   ```
   - Se usa `git switch` y no `git checkout`: `switch` solo cambia de rama, mientras que `checkout` también restaura archivos y es más fácil equivocarse.
   - No hace falta `git fetch` antes: `git pull` ya hace `fetch` y después une los cambios. `git fetch` solo sirve para ver qué ha cambiado sin tocar tu rama (por ejemplo, `git fetch` y luego `git log main..origin/main`).
   - Basta con `git pull`, sin `origin main`: estando en `main`, Git ya sabe que su rama remota es `origin/main`. Cuidado con `git pull origin main` desde otra rama: une `main` a esa rama.
2. Haz commits pequeños, cada uno con un solo propósito.
3. Antes de subir la rama, pasa las mismas comprobaciones que el CI:
   ```bash
   make check
   ```
4. Sube la rama y abre un pull request hacia `main`.

Los *hooks* de pre-commit (se instalan con `make install`) revisan el código antes de cada commit.

## Nombres de rama

Formato: `tipo/descripcion-en-kebab-case`. El tipo es el mismo que el del commit.

| Tipo | Para qué |
|---|---|
| `feat/` | Nueva funcionalidad |
| `fix/` | Corrección de errores |
| `refactor/` | Refactorización |
| `test/` | Tests |
| `docs/` | Documentación |
| `build/` | Dependencias, Docker y herramientas |
| `ci/` | CI/CD |
| `chore/` | Mantenimiento |
| `hotfix/` | Corrección urgente |

Ejemplos: `feat/event-module`, `fix/mongodb-connection`, `test/authentication`, `build/makefile`.

## Mensajes de commit

Se usa [Conventional Commits](https://www.conventionalcommits.org/es/).

Formato: `tipo(ámbito): descripción`. El ámbito es opcional y suele ser el módulo (`alert`, `events`, `auth`...).

| Tipo | Para qué |
|---|---|
| `feat` | Nueva funcionalidad |
| `fix` | Corrección de errores |
| `refactor` | Reestructuración del código sin cambiar su comportamiento |
| `test` | Añadir o modificar tests |
| `docs` | Cambios en la documentación |
| `style` | Formato del código |
| `build` | Dependencias y configuración |
| `ci` | Cambios en CI/CD |
| `chore` | Tareas de mantenimiento |
| `perf` | Mejoras de rendimiento |

Ejemplos:

```
feat(auth): add JWT authentication
fix(mongodb): handle connection errors
test(events): add repository tests
refactor(settings): simplify configuration
```

## Dependencias

- Añadir una dependencia: `uv add <paquete>`
- Añadir una dependencia solo de desarrollo (tests, linters): `uv add --dev <paquete>`
- Eliminar una dependencia: `uv remove <paquete>`

Haz commit de `pyproject.toml` **y** `uv.lock` juntos: el CI instala con `uv sync --locked` y falla si el lock no coincide con `pyproject.toml`.
