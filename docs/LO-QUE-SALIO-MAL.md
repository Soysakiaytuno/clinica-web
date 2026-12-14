# Bitácora de Incidentes — Lo que salió mal y cómo se resolvió

Este registro documenta problemas reales encontrados durante la construcción del proyecto, su causa raíz, la corrección aplicada y las medidas preventivas para no repetirlos.

---

## Incidente 01 · Ruta de montaje desalineada para el script inicial de PostgreSQL

- **Componente afectado:** `docker-compose.yml` (servicio `db`) y carpeta `db/`
- **Síntoma:** Al inicializar el contenedor de PostgreSQL (`postgres:16-alpine`), no se ejecutaba el script `esquemas.sql` y los esquemas `clinica` y `operaciones` no existían en la base de datos `clinica_web`.
- **Causa raíz:** En la configuración inicial de `docker-compose.yml` el volumen de inicialización apuntaba a `./infra/postgres:/docker-entrypoint-initdb.d:ro`, mientras que en el repositorio el archivo `esquemas.sql` se encontraba ubicado en `./db/`. Al montar un directorio vacío/inexistente, el entrypoint oficial de PostgreSQL no encontraba scripts `.sql` que ejecutar.
- **Solución aplicada:**
  1. Se alineó el montaje del volumen en `docker-compose.yml` a `./db:/docker-entrypoint-initdb.d:ro`.
  2. Se recreó el volumen inicial de PostgreSQL (`docker compose down -v && docker compose up -d db`) porque `/docker-entrypoint-initdb.d` solo se ejecuta cuando el directorio de datos (`postgres_data`) está vacío.
- **Lección aprendida / Prevención:** Verificar siempre que las rutas de volúmenes en `docker-compose.yml` coincidan exactamente con la estructura real del monorepo y confirmar la creación de esquemas ejecutando `\dn` mediante `psql`.

---

## Incidente 02 · Codificación UTF-16 con BOM en `db/esquemas.sql` generada por PowerShell

- **Componente afectado:** `db/esquemas.sql` y arranque inicial de PostgreSQL (`clinica_postgres`)
- **Síntoma:** Aun con el volumen `./db` correctamente montado, PostgreSQL fallaba al parsear `esquemas.sql` durante el bootstrap inicial (caracteres nulos/inválidos al inicio del archivo), impidiendo la creación automática de los esquemas `clinica` y `operaciones`.
- **Causa raíz:** El archivo `db/esquemas.sql` había sido generado usando redirección en Windows PowerShell (`>` / `Out-File`), que en Windows PowerShell 5.1 guarda los archivos por defecto en **UTF-16 LE con BOM**. El cliente `psql` dentro del contenedor Linux (`postgres:16-alpine`) espera archivos SQL en **UTF-8 sin BOM**, interpretando los bytes BOM/UTF-16 como error de sintaxis.
- **Solución aplicada:**
  1. Se reescribió `db/esquemas.sql` explícitamente en **UTF-8 sin BOM** (registrado en el commit `bb0ff4a`).
  2. Se reinicializó el contenedor de base de datos y se validó con `psql -c "\dn"` que tanto `clinica` como `operaciones` quedaran creados correctamente bajo el usuario `clinica_admin`.
- **Lección aprendida / Prevención:** En Windows, evitar crear archivos SQL, YAML, `.env` o scripts de configuración con `>` en PowerShell 5.1; usar siempre el editor configurado en **UTF-8 sin BOM** o utilidades explícitas que garanticen UTF-8 puro.

---

## Incidente 03 · Desajuste de claim Auth0 y errores de definición en el Blueprint de Farmacia

- **Componente afectado:** `flask/app/auth/auth0_jwt.py` y `flask/app/vista/farmacia_rutas.py`
- **Síntoma:** Al preparar la primera ruta protegida `POST /api/farmacia/validar-simulacion` para probar respuestas `401` y `403`, se detectaron cuatro fallos previos a la prueba en vivo:
  1. `@staticmethod` colocado sobre una función de módulo (`get_jwks_client`) en `auth0_jwt.py`.
  2. Desajuste entre el namespace del claim de rol enviado por la Action de Auth0 (`https://clinica-web/rol`) y el leído en Flask (`https://clinica.com/rol`).
  3. Typo `jsonfy` en lugar de `jsonify` en `farmacia_rutas.py`.
  4. `url_prefix="/farmacia"` sin `/api` y `@farmacia_bp.route(...)` sin `methods=["POST"]`, lo que habría provocado `404` / `405` al recibir `POST /api/farmacia/validar-simulacion`.
- **Solución aplicada:**
  1. Se removió `@staticmethod`, se alineó el claim a `https://clinica-web/rol` y se normalizó el rol a mayúsculas (`.upper()`).
  2. Se corrigió `jsonify`, se ajustó `url_prefix="/api/farmacia"` y se usó `@farmacia_bp.post("/validar-simulacion")` encima de `@requires_role("FARMACIA")`.
  3. Se reconstruyó el contenedor `flask` (`docker compose up -d --build flask`) para instalar `PyJWT[crypto]` y recargar las variables de Auth0 desde `.env`, verificando respuestas `401` sin token y con token inválido.
- **Lección aprendida / Prevención:** Mantener una convención única de *namespace* de claims entre Auth0, Django y Flask (`https://clinica-web/rol`), usar siempre los decoradores específicos de método en Flask (`@bp.post`, `@bp.get`) y reconstruir la imagen cada vez que se agregue una dependencia a `requirements.txt`.
