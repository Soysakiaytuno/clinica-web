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

---

## Incidente 04 · Extracción incorrecta de `sub` y omisión de `email` en `GET /api/auth/me`

- **Componente afectado:** `django/clinica/vista/auth_views.py`
- **Síntoma:** Al conectar la vista `validar_usuario` con `sincronizar_usuario_auth0(...)`, la variable `sub` estaba leyendo el claim de correo (`https://clinica-web/email`) y no se pasaba el argumento obligatorio `email`, lo que habría provocado un `TypeError` al recibir un JWT válido.
- **Causa raíz:** Error de mapeo de claims al escribir la vista manualmente.
- **Solución aplicada:** Se separó correctamente `sub = payload.get("sub", "")` y `email = payload.get("https://clinica-web/email") or payload.get("email", "")`, pasándolos ambos a `sincronizar_usuario_auth0(...)` (commit `ba8e7ad`).
- **Lección aprendida / Prevención:** Verificar siempre las firmas exactas entre capas (`vista` → `servicio`) y probar con `curl` antes de abrir el Pull Request.

---

## Incidente 05 · Colisión de imports `test.fakes` y reloj real en `test_flask_laboratorio.py`

- **Componente afectado:** `test/test_django_reglas.py`, `test/test_flask_farmacia_enfermeria.py`, `test/test_flask_laboratorio.py` y `flask/app/servicio/laboratorio.py`
- **Síntoma:**
  1. Al correr `python -m pytest -v`, la colección falló con `ModuleNotFoundError: No module named 'test.fakes'` y `No module named 'flask.app.servicio'`.
  2. En `test_rn10_prueba_sensible_bloqueada_al_paciente_hasta_confirmacion_medica`, el test fallaba por horario (`RN-03`) al ejecutarse después de las 12:00 y por intentar saltar directo de `TOMADA` a `VALIDADA` sin pasar por `EN_PROCESO` y `PEND_CONFIRMACION`.
- **Causa raíz:**
  1. Al mover accidentalmente la carpeta `test/` dentro de `flask/test/` y luego devolverla a la raíz, VS Code reescribió automáticamente `from fakes` por `from test.fakes`, chocando con el paquete interno `test` de la librería estándar de Python.
  2. No inyectar `RelojFijo` en `recepcionar_muestra` hizo que el test dependiera de la hora real del sistema.
- **Solución aplicada:** Se restauró `test/` en la raíz, se corrigieron los imports a `from fakes import ...` y `from app.servicio ...`, se inyectó `RelojFijo(10:00)` y se respetó la secuencia completa de `TRANSICIONES_MUESTRA` (`TOMADA -> EN_PROCESO -> PEND_CONFIRMACION -> VALIDADA`), logrando **29 passed en 0.75 s**.
- **Lección aprendida / Prevención:** Nunca omitir `RelojFijo` en pruebas que involucren reglas dependientes de fecha u hora, y revisar los imports cuando el IDE realiza refactors automáticos al mover carpetas.

---

## Incidente 06 · Datos genéricos y estados desalineados en la primera versión de `db/seed_100k.py`

- **Componente afectado:** `db/seed_100k.py` y datos poblados en `clinica` / `operaciones`
- **Síntoma:** La primera versión del seed generaba textos obviamente sintéticos (`"Nombre0"`, `"Apellido0"`, `"Medicamento_0"`, `"Motivo clínico #0"`, signos vitales idénticos) y usaba estados que no coincidían con los modelos/servicios (`"ATENDIDA"` en `citas_consultas` en lugar de `"COMPLETADA"`, `"COMPLETADA"` en `dispensaciones` en lugar de `"COMPLETA"`, `precio_base` unitario en lugar de `precio_unitario * cantidad`, y `date` en `recetas_ordenes.fecha_emision`).
- **Causa raíz:** Uso de plantillas numéricas rápidas sin validar contra las enumeraciones de los modelos ni contra `farmacia.py`.
- **Solución aplicada:** Se reescribió `db/seed_100k.py` con catálogos clínicos realistas (nombres, direcciones, medicamentos controlados/receta/venta libre, diagnósticos CIE-10, pruebas sensibles VIH/VDRL y signos vitales por triaje), se alinearon todos los estados y tipos, y se ejecutó `--reset` verificando 100,000 filas en cada una de las 6 tablas transaccionales (commit `910931a`).
- **Lección aprendida / Prevención:** Todo script de seed debe respetar exactamente las mismas enumeraciones (`choices`) y fórmulas que la capa `servicio/` y `modelos/`.

---

## Incidente 07 · Falta de `vite-env.d.ts` al compilar TypeScript (`TS2339`)

- **Componente afectado:** `frontend/src/api/httpClient.ts` y `frontend/src/main.tsx`
- **Síntoma:** Al ejecutar el primer `npm run build` (`tsc -b && vite build`), TypeScript falló con 6 errores `TS2339: Property 'env' does not exist on type 'ImportMeta'`.
- **Causa raíz:** Al crear la configuración de Vite + TypeScript desde cero no se había incluido el archivo de declaración `frontend/src/vite-env.d.ts` con `/// <reference types="vite/client" />`, necesario para que TypeScript reconozca `import.meta.env`.
- **Solución aplicada:** Se agregó `frontend/src/vite-env.d.ts` y `npm run build` compiló sin errores en `1.29 s`.
- **Lección aprendida / Prevención:** Incluir siempre `src/vite-env.d.ts` desde el bootstrap de cualquier proyecto Vite + TypeScript.

---

## Incidente 08 · `Callback URL mismatch` en Auth0 y *race condition* post-login en `HomeRedirect`

- **Componente afectado:** Auth0 Dashboard, `frontend/src/auth/AuthContext.tsx`, `frontend/src/pages/HomeRedirect.tsx` y `frontend/src/pages/LoginPage.tsx`
- **Síntoma:**
  1. Al presionar *Iniciar sesión con Auth0*, Auth0 mostró `Callback URL mismatch`.
  2. Tras agregar `http://localhost:5173` en Auth0, la app volvía del login pero se quedaba atrapada en `/login` sin avanzar ni mostrar mensaje de error.
- **Causa raíz:**
  1. `http://localhost:5173` no estaba registrado en *Allowed Callback URLs*, *Allowed Logout URLs* y *Allowed Web Origins* de la SPA en Auth0.
  2. En el primer render posterior al callback (`isAuthenticated = true`, `isLoading = false`), `useEffect` todavía no había disparado `sincronizarPerfil()`, por lo que `cargandoPerfil` era `false` y `rol` era `null`; `HomeRedirect` interpretaba `rol === null` y redirigía de vuelta a `/login`. Además, `LoginPage` no mostraba `error` de `useAuth0()`.
- **Solución aplicada:**
  1. Se registró `http://localhost:5173` en las 3 listas de Auth0 Dashboard.
  2. Se agregó el estado `sincronizado` en `AuthContext` (`estaCargando = isAuthenticated && (!sincronizado || cargandoPerfil)`), se evitó que `HomeRedirect` rebote a `/login` (mostrando botón *Reintentar*) y se visibilizaron los errores de Auth0 en `LoginPage` (commit `95b8b4a`).
- **Lección aprendida / Prevención:** Nunca asumir que `cargando === false` implica que una sincronización asíncrona ya terminó; usar una bandera explícita `sincronizado` y mostrar siempre los errores del proveedor de identidad en la pantalla de login.

---

## Incidente 09 · Violación de la Regla de los Hooks y estado no reactivo en `AdminMetricasPage.tsx`

- **Componente afectado:** `frontend/src/pages/admin/AdminMetricasPage.tsx`
- **Síntoma:** Error de compilación en la línea `await useApiFetch<MetricasAdminResponse>(...)` y variables `let metricas`, `let loading`, `let error` declaradas a nivel de módulo fuera del componente React.
- **Causa raíz:** En React los Hooks (`useApiFetch`, `useState`, `useCallback`, `useEffect`) solo pueden invocarse en el nivel superior de un componente funcional, y `useApiFetch()` es un hook que retorna `{ apiFetch }` (la función genérica que realiza el `fetch`). Además, mutar variables `let` fuera del componente no dispara re-renders.
- **Solución aplicada:** Se movió todo el estado a `useState` dentro de `AdminMetricasPage`, se desestructuró `const { apiFetch } = useApiFetch()` y se disparó la carga inicial desde `useEffect`, logrando compilación limpia y visualización de las 7 tarjetas KPI sobre los 600,000 registros (commit `59491f3`).
- **Lección aprendida / Prevención:** Mantener todos los Hooks en el nivel superior del componente y usar `useState`/`useEffect` para cualquier dato asíncrono que deba reflejarse en la UI.

---

## Incidente 10 · Error `400 personal_id obligatorio` en `/ausencias` y campos UUID crudos en formularios

- **Componente afectado:** `django/clinica/servicio/auth_service.py`, `django/clinica/vista/ausencias_views.py` y las 6 vistas operativas de `frontend/src/pages/`
- **Síntoma:**
  1. Al probar `POST /api/ausencias` desde la UI con un usuario real autenticado vía Auth0, el backend devolvía `400 · El campo 'personal_id' es obligatorio.` porque el formulario no tenía (ni debía tener) un campo para escribir el propio ID.
  2. Los formularios de Citas, Órdenes, Farmacia, Laboratorio, Enfermería y aprobación de Ausencias pedían UUIDs crudos (`ID Paciente`, `ID Médico`, `ID Consulta origen`, `ID Orden`), dificultando la usabilidad real.
- **Causa raíz:** `sincronizar_usuario_auth0` creaba automáticamente el perfil en `clinica.pacientes` para el rol `PACIENTE`, pero no aseguraba el perfil equivalente en `clinica.personal` para roles de staff (`MEDICO`, `ENFERMERIA`, `LABORATORIO`, `FARMACIA`, `ADMIN`). Además, faltaban endpoints livianos de catálogos para poblar selectores legibles.
- **Solución aplicada:**
  1. Se agregó `usuario_repo.asegurar_perfil_personal(usuario)` en `auth_service.py` y como respaldo en `ausencias_views.py` y `citas_views.py` (commit `7c2e923`).
  2. Se expusieron `GET /api/catalogos/pacientes` y `GET /api/catalogos/personal` y se reemplazaron todos los campos UUID crudos por `<select>` legibles con nombre, CI, especialidad y descripción en las 6 pantallas operativas.
- **Lección aprendida / Prevención:** Nunca exigir al usuario final escribir UUIDs internos en formularios y garantizar la creación idempotente tanto de `Paciente` como de `Personal` al sincronizar identidades desde Auth0.
