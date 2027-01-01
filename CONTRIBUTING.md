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
4. Sube la rama y abre un pull request hacia `main`. **El título del PR sigue Conventional Commits** (por ejemplo `feat(incident): create incidents`): al fusionar con *squash*, ese título es el mensaje del commit que llega a `main`, y release-please lo usa para la versión y el `CHANGELOG.md`.
5. Fusiona con **Squash and merge**: todo el PR queda en un solo commit. Con *merge commit*, release-please cuenta el commit original y también el de merge, y cada cambio sale repetido en el `CHANGELOG.md`.
6. Limpia tu copia local:
   ```bash
   git switch main
   git pull
   git fetch --prune                      # Borra las referencias a ramas que ya no existen en GitHub
   git branch -d feat/nombre-del-cambio   # Borra la rama local (-d solo si ya está fusionada)
   ```
   Con *squash*, Git no reconoce la rama como fusionada (sus commits no están en `main`, solo el commit nuevo) y `git branch -d` se niega: usa `git branch -D` cuando el PR ya esté fusionado.

   Para que `fetch` y `pull` hagan el `--prune` solos: `git config --global fetch.prune true`.

Los *hooks* de pre-commit (se instalan con `make install`) revisan el código antes de cada commit.

## Configuración del repositorio en GitHub

En **Settings → General → Pull Requests**:

- ☐ **Allow merge commits**: desmarcado.
- ✅ **Allow squash merging**, con *Default commit message* = **Default to pull request title**.
- ☐ **Allow rebase merging**: desmarcado.
- ✅ **Always suggest updating pull request branches**: el PR muestra un botón "Update branch" cuando `main` tiene cambios nuevos que la rama no tiene.
- ☐ **Allow auto-merge**: desmarcado. Cada PR se fusiona a mano, después de revisarlo.
- ✅ **Automatically delete head branches**: la rama se borra en GitHub al fusionar su PR.

Estas casillas se guardan solas al marcarlas: la página no tiene botón de guardar.

Los permisos de GitHub Actions que necesitan las releases están en [Versiones y releases](#versiones-y-releases).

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

## Versiones y releases

Las versiones se suben solas con [release-please](https://github.com/googleapis/release-please), a partir de los mensajes de commit. Por eso es importante usar bien Conventional Commits.

| Commit que llega a `main` | La versión sube |
|---|---|
| `fix:` | *patch*: 0.1.0 → 0.1.1 |
| `feat:` | *minor*: 0.1.0 → 0.2.0 |
| `feat!:` o `BREAKING CHANGE:` en el cuerpo | *major*, pero mientras la versión sea 0.x sube la *minor* (`bump-minor-pre-major`) |
| `docs:`, `test:`, `ci:`, `build:`, `refactor:`, `style:`, `chore:` | No sube la versión ni sale en el `CHANGELOG.md` (están ocultos con `changelog-sections`) |

Cómo funciona (`.github/workflows/release.yml`):

1. Cada vez que se fusiona algo en `main`, release-please abre o actualiza un **PR de release**. Ese PR sube la versión en `pyproject.toml` y `uv.lock` y añade los cambios al `CHANGELOG.md`.
2. Cuando se fusiona ese PR, release-please crea el tag (por ejemplo `v0.2.0`) y la release en GitHub.

La configuración está en `release-please-config.json`, y la versión actual en `.release-please-manifest.json`. No edites la versión a mano.

Qué hace cada opción de `release-please-config.json` (JSON no admite comentarios, por eso se explica aquí):

| Opción | Qué hace |
|---|---|
| `bootstrap-sha` | Commit desde el que empieza a contar. Los commits anteriores (fases 1 a 3) no entran en el primer `CHANGELOG.md`. |
| `release-type: python` | Sabe subir la versión en `pyproject.toml`. |
| `package-name` | Nombre del proyecto, el mismo que en `pyproject.toml`. |
| `bump-minor-pre-major` | Mientras la versión sea 0.x, un cambio incompatible sube la *minor* y no la *major*, para no saltar a 1.0.0 por accidente. |
| `include-v-in-tag: true` | Los tags llevan "v": `v0.2.0`. Es el valor por defecto, pero se pone explícito. |
| `include-component-in-tag: false` | Los tags no llevan el nombre del paquete (`sentinelhub-v0.2.0`). Esa opción es para monorepos con varios paquetes; aquí solo hay uno. |
| `changelog-path` | Archivo donde se escriben los cambios de cada versión. |
| `changelog-sections` | Qué tipos de commit salen en el `CHANGELOG.md` y con qué título. Los marcados `hidden: true` no salen **y no suben la versión**: release-please solo saca versión por los tipos visibles (`feat`, `fix`, `perf`, `revert`). Sin esta opción, `docs:` también subiría la versión. |
| `extra-files` (`uv.lock`) | Sube también la versión de `sentinelhub` en `uv.lock`. Si no, el CI fallaría con `uv sync --locked`, porque el lock no coincidiría con `pyproject.toml`. |

Requisito en GitHub: **Settings → Actions → General → Workflow permissions** → marcar **"Allow GitHub Actions to create and approve pull requests"**. Sin esta opción, release-please no puede abrir el PR de release.

- En ese mismo apartado, deja seleccionado **"Read repository contents and packages permissions"**: `release.yml` ya pide permiso de escritura por su cuenta (`permissions:`), y así los demás workflows siguen siendo de solo lectura.
- No la confundas con el apartado **"Actions permissions"**, más arriba en la misma página: ese decide qué acciones se pueden usar. Debe quedarse en **"Allow all actions and reusable workflows"**. Si se limita a las acciones de la cuenta, se bloquean `actions/checkout`, `astral-sh/setup-uv` y `release-please-action`, y fallan el CI y la release.

### Token propio (opcional)

Por defecto el workflow usa el `GITHUB_TOKEN` que GitHub crea en cada ejecución, y con eso basta. Hace falta un token propio solo si se quiere que el CI se ejecute en el PR de release, o que el tag nuevo dispare otros workflows (por ejemplo, publicar una imagen Docker). GitHub no lanza workflows a partir de acciones hechas con `GITHUB_TOKEN`, para evitar bucles.

Para crearlo (*fine-grained personal access token*):

1. En GitHub: foto de perfil → **Settings** → **Developer settings** → **Personal access tokens** → **Fine-grained tokens** → **Generate new token**.
2. **Expiration**: elige una fecha (por ejemplo, 90 días). Cuando caduque, las releases fallarán hasta que lo renueves.
3. **Repository access**: **Only select repositories** → solo este repositorio.
4. **Permissions** → *Repository permissions*:
   - **Contents**: Read and write (tags y releases).
   - **Pull requests**: Read and write (el PR de release).
5. **Generate token** y cópialo: GitHub no lo vuelve a mostrar.
6. En el repositorio: **Settings** → **Secrets and variables** → **Actions** → **New repository secret**, con nombre `RELEASE_PLEASE_TOKEN` y el token como valor.
7. Descomenta la línea `token:` en `.github/workflows/release.yml`.

El token queda ligado a tu cuenta: lo que haga release-please aparecerá como hecho por ti. Nunca lo pegues en el código ni en un commit, solo en el secret.

## Dependencias

- Añadir una dependencia: `uv add <paquete>`
- Añadir una dependencia solo de desarrollo (tests, linters): `uv add --dev <paquete>`
- Eliminar una dependencia: `uv remove <paquete>`

Haz commit de `pyproject.toml` **y** `uv.lock` juntos: el CI instala con `uv sync --locked` y falla si el lock no coincide con `pyproject.toml`.
