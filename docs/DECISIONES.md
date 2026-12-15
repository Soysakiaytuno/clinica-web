# Registro de Decisiones Arquitectónicas (ADRs) y Diseño Técnico — Clínica Ordoñez

> **Regla de mantenimiento del proyecto:** Toda decisión de diseño, librería adicional, patrón o función auxiliar no solicitada explícitamente debe quedar registrada y justificada en este documento, priorizando siempre **simplicidad, legibilidad y mínimo acoplamiento**.

---

## ADR-01 · Reparto de dominio entre Django y Flask sobre PostgreSQL por esquemas

- **Estado:** Aceptada e implementada
- **Contexto:** El sistema integra áreas con perfiles distintos: gestión clínica/identidad (pacientes, personal, ausencias, citas/consultas, recetas/órdenes y auditoría) y flujos operativos de alta frecuencia (lotes de farmacia, dispensaciones, muestras de laboratorio y procedimientos de enfermería).
- **Decisión:**
  - Utilizar **una única instancia de PostgreSQL 16** (`clinica_web`) dividida en dos esquemas explícitos creados en `db/esquemas.sql`: `clinica` y `operaciones`.
  - **Django + DRF (`:8000`)** es el dueño exclusivo de escritura y migraciones del esquema `clinica`.
  - **Flask + SQLAlchemy + Alembic (`:5000`)** es el dueño exclusivo de escritura y migraciones del esquema `operaciones`.
  - **Sin llaves foráneas físicas cruzadas** entre esquemas: las referencias desde `operaciones` hacia `clinica` (`orden_id`, `paciente_id`, `dispensado_por_id`, `confirmado_por_medico_id`) son columnas `UUID` indexadas validadas a nivel de aplicación.
- **Justificación:** Evita acoplamiento entre los motores de migración (Django ORM y Alembic), previene bloqueos de despliegue cruzados y permite evolucionar cada servicio de forma independiente manteniendo un solo motor de base de datos fácil de respaldar y operar.

---

## ADR-02 · Autenticación única con Auth0 (JWT RS256) y autorización RBAC dual

- **Estado:** Aceptada
- **Contexto:** La arquitectura se despliega con frontend SPA (React) y dos backends independientes (`django` y `flask`) que en producción correrán en subdominios separados (`dominio`, `admin`, `backend`, `servicios`). Además, se requiere inicio de sesión con usuario/contraseña, Google y GitHub sin duplicar gestión de usuarios.
- **Decisión:**
  - Delegar la autenticación en **Auth0** emitiendo un único token **JWT firmado con RS256** (criptografía asimétrica verificada mediante las llaves públicas JWKS del tenant).
  - Mantener la tabla `clinica.usuarios` como fuente de verdad del rol (`rol_id`) y estado `activo`, vinculando cada cuenta mediante `auth0_sub` (único) y `email` (único).
  - Implementar validación **RBAC dual**: tanto Django como Flask verifican el JWT RS256 en cada petición protegida (`401` si falta o es inválido, `403` si el rol o la propiedad del recurso no corresponden).
- **Alternativas descartadas y por qué:**
  1. **Autenticación manual propia + JWT HS256:** Se descartó por riesgos de seguridad (almacenar contraseñas, implementar flujos de recuperación, rotación y protección contra fuerza bruta desde cero) y porque HS256 exige compartir la misma clave secreta simétrica entre múltiples servicios, ampliando la superficie de compromiso y consumiendo tiempo valioso del cronograma.
  2. **Cookies de sesión independientes (Django sessions / Flask sessions):** Se descartaron porque con dos backends y un frontend en subdominios distintos aparecen problemas de `SameSite=None`, `Secure`, `CORS` con credenciales y protección `CSRF` duplicada, además de obligar a mantener dos sesiones sincronizadas para un mismo usuario.

---

## ADR-03 · Volumen de datos ≥ 100,000 registros coherentes y estrategia de catálogos fijos

- **Estado:** Aceptada (diseño listo para implementación de seed)
- **Contexto:** El requisito no funcional de escalabilidad exige probar el sistema con al menos **100,000 registros coherentes** en tablas transaccionales, con paginación, filtrado y ordenamiento en servidor sobre PostgreSQL.
- **Decisión:**
  - Generar los ≥ 100,000 registros mediante un **script de carga masiva reproducible** (semilla determinista e inserciones por lotes/`COPY` o `bulk_create`) distribuido en las **6 tablas transaccionales**:
    1. `clinica.citas_consultas`
    2. `clinica.recetas_ordenes`
    3. `clinica.auditoria_eventos`
    4. `operaciones.dispensaciones`
    5. `operaciones.muestras_lab`
    6. `operaciones.procedimientos_enfermeria`
  - Mantener **catálogos y tablas maestras fijas/acotadas** en `roles` (6 roles), `usuarios`, `pacientes`, `personal`, `ausencias_personal` y `lotes_farmacia`.
- **Justificación:** En una clínica real los catálogos (roles, médicos, inventario base de lotes y padrón de pacientes) crecen mucho más lento que las transacciones diarias (consultas, recetas, dispensaciones, muestras, procedimientos y eventos de auditoría). Mantener los maestros fijos y acotados garantiza coherencia referencial (las `orden_id` y `paciente_id` en `operaciones` apuntan a UUIDs reales de `clinica`), evita explosión innecesaria de datos basura y permite medir el rendimiento real de índices y paginación sobre escenarios realistas.

---

## Registro de Decisiones Técnicas de Implementación (Bitácora)

Esta sección documenta todas las decisiones de diseño, librerías y funciones auxiliares introducidas durante la implementación base de `django/`, `flask/` y `docker-compose.yml`, priorizando simplicidad y claridad:

| # | Área | Decisión implementada | Justificación |
| :--- | :--- | :--- | :--- |
| **DT-01** | Django · PostgreSQL | Uso de `OPTIONS: {"options": "-c search_path=clinica,public"}` en `django/config/settings.py` en lugar de `db_table = '"clinica"."tabla"'`. | Garantiza que **todas** las tablas creadas por Django (incluidas `django_migrations` y `django_content_type`) se alojen en `clinica`, dejando `public` vacío y evitando errores de doble comillado en índices y constraints. |
| **DT-02** | Django · Apps | Exclusión de `django.contrib.admin` y `django.contrib.auth` en `INSTALLED_APPS`, y configuración de `UNAUTHENTICATED_USER: None` en `REST_FRAMEWORK`. | Cumple la prohibición del panel `/admin` nativo y evita crear 7 tablas `auth_*`/`django_admin_log` innecesarias en `clinica`, ya que la identidad se gestiona con Auth0 y `clinica.usuarios`. |
| **DT-03** | Django · Capas | Archivo puente `django/clinica/models.py` que re-exporta los modelos de `django/clinica/modelos/`. | Permite mantener la carpeta `modelos/` con un archivo por entidad (simplicidad y orden) mientras el comando estándar `manage.py makemigrations` descubre todos los modelos sin configuración extra. |
| **DT-04** | Flask · Arquitectura | Patrón *Application Factory* (`create_app()` en `flask/app/__init__.py`), instancia `db = SQLAlchemy()` aislada en `flask/app/modelos/base.py` y entrypoint `flask/wsgi.py`. | Evita importaciones circulares entre la app, los modelos y las rutas; facilita pruebas aisladas y estandariza el arranque tanto con `flask run` como con `gunicorn`. |
| **DT-05** | Flask · Configuración | Función auxiliar `build_database_uri()` en `flask/app/config.py` usando `urllib.parse.quote_plus` + `SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}`. | Escapa de forma segura caracteres especiales en contraseñas de `.env` y `pool_pre_ping` evita errores por conexiones cerradas en el pool de PostgreSQL. |
| **DT-06** | Flask · Alembic | Configuración de `version_table_schema="operaciones"` y función filtro `include_name()` en `flask/migrations/env.py`. | Restringe `alembic --autogenerate` estrictamente al esquema `operaciones`, evitando que Alembic inspeccione o genere operaciones destructivas sobre las tablas de Django en `clinica` o en `public`. |
| **DT-07** | Docker · Runtime | Actualización de `flask/Dockerfile` de `python:3.8` (EOL) a `python:3.12-slim` (igual que Django) y uso del driver `psycopg[binary]==3.2.6` en ambos servicios. | Unifica la versión de Python y el driver oficial moderno de PostgreSQL entre ambos backends sin requerir compiladores C en la imagen Docker, manteniendo contenedores pequeños y rápidos. |
| **DT-08** | Integridad · Datos | Uso de `on_delete=models.PROTECT` (Django) y `ondelete="RESTRICT"` (SQLAlchemy) en relaciones clínicas/operativas, y `SET_NULL` solo en referencias opcionales (`suplente`, `consulta_origen`). | Refuerza a nivel de base de datos la regla `RN-05` impidiendo borrados físicos en cascada que destruyan el historial clínico o de dispensaciones. |
| **DT-09** | Rendimiento · Índices | Creación de índices compuestos en los modelos desde la migración inicial (ej. `idx_cita_paciente_fecha`, `idx_receta_paciente_tipo_est`, `idx_lote_medicamento_venc`, `idx_dispensacion_orden`). | Prepara las tablas desde el inicio para soportar ≥ 100,000 registros (ADR-03) con consultas paginadas y filtradas eficientes sin migraciones correctivas posteriores. |
| **DT-10** | Observabilidad | Endpoints `GET /api/health` en Django (`SELECT 1, current_schema()`) y Flask (verificación de conexión y existencia del esquema `operaciones`) retornando `200` o `503`. | Permite diagnosticar de forma inmediata y simple si cada backend está conectado a PostgreSQL y apuntando al esquema correcto. |
| **DT-11** | Flask · Auth0 JWT | Adopción de `PyJWT[crypto]` (`PyJWKClient`) y decorador `@requires_role(*roles_permitidos)` en `flask/app/auth/auth0_jwt.py`, leyendo el claim personalizado `https://clinica-web/rol` (normalizado con `.upper()`) inyectado por Auth0 Post-Login Action. | Permite validar tokens RS256 contra las llaves públicas JWKS de Auth0 con código mínimo, legible y reutilizable en cualquier Blueprint de Flask (`401` si falta o falla el token, `403` si el rol no está autorizado). |
| **DT-12** | Django · Identidad Auth0 | Uso de `PyJWT[crypto]` con `@lru_cache(maxsize=1)` en `get_jwks_client()`, `ROLES_VALIDOS` centralizados, excepciones de dominio (`UsuarioInactivoError`, `RolNoConfiguradoError`) en `auth_service.py`, y campos `documento_identidad`, `apellidos` y `fecha_nacimiento` opcionales (`null=True`/`blank=True`) en `Paciente` (migración `0002`). | Cachea las llaves JWKS para evitar llamadas repetitivas a Auth0, separa errores de negocio de respuestas HTTP (`403` si `activo=False`) y permite crear el perfil inicial de `Paciente` al primer login por Auth0/Google/GitHub sin inventar datos falsos de CI o fecha de nacimiento. |
| **DT-13** | Reglas · Patrones de diseño | Adopción de 5 patrones ligeros en Python puro para `servicio/`: (1) Máquina de Estados mediante diccionarios de transiciones, (2) Cláusulas de guarda (*fail-fast*) con 3 excepciones de dominio (`ReglaNegocioError` 422, `PermisoDenegadoError` 403, `RecursoNoEncontradoError` 404), (3) Estrategias funcionales parametrizadas desde `reglas_config.py`, (4) Soft-Cancel + Auditoría append-only sin `DELETE` físico, y (5) Inyección de `Reloj` (`RelojSistema`/`RelojFijo`), repositorios y adaptador `notificador_clinica`. | Mantiene el código simple, legible y 100% desacoplado de PostgreSQL/HTTP, permitiendo ejecutar toda la suite `pytest` con repositorios `Fake` en < 2 s sin levantar Docker. Se descartaron Event Bus/CQRS y jerarquías OOP pesadas para evitar sobre-ingeniería. |
| **DT-14** | BD · Seed 100k realista | Implementación de `db/seed_100k.py` con `psycopg.copy` (`COPY ... FROM STDIN`), semilla determinista `random.Random(42)`, flag `--reset` y catálogos curados en memoria (nombres/direcciones reales, medicamentos clasificados por controlados/receta/venta libre, diagnósticos CIE-10, pruebas sensibles VIH/VDRL y pool de signos vitales por triaje) en lugar de `Faker` o `INSERT` fila por fila. | Inserta 600,000 registros transaccionales (100,000 en cada una de las 6 tablas) + catálogos realistas en ~25 s sin dependencias externas, cumpliendo `ADR-03` con datos creíbles para demos y pruebas de rendimiento. |
| **DT-15** | Testing · Suite sin BD | Configuración de `test/conftest.py` agregando `django/` y `flask/` a `sys.path`, `test/fakes.py` con entidades `dataclass` + repositorios `Fake` en memoria + `FakeNotificadorClinica`, evitando importar `django.setup()` o conectar a PostgreSQL. | Garantiza ejecución determinista de las 12 reglas de negocio (`29 passed` en `0.75 s`) independientemente de Docker o de la hora real del sistema gracias a `RelojFijo`. |
| **DT-16** | API · Paginación y Sync Interna | Helpers ligeros de paginación en servidor (`MAX_PAGE_SIZE = 100` + *whitelist* de columnas ordenables en Django y SQLAlchemy 2), decorador `@requires_internal_key` usando `hmac.compare_digest` para `X-Internal-Service-Key`, y adaptador `NotificadorClinicaHTTP` con `urllib.request` (stdlib) y timeout de 3 s. | Evita consultas sin límite sobre 100k filas y errores `500` por ordenamientos inválidos, protege la comunicación `Flask → Django` contra timing attacks y evita agregar librerías HTTP extra manteniendo las imágenes livianas. |
| **DT-17** | CORS y Base SPA React+TS | Middleware CORS propio en Django (`django/config/cors.py`) y hooks `before_request`/`after_request` en Flask (`flask/app/cors.py`) validando `Origin` contra `CORS_ALLOWED_ORIGINS` (sin `*`), con `Vary: Origin` y respuesta `204` a `OPTIONS` antes de JWT; SPA en `frontend/` con Vite + React + TypeScript, `@auth0/auth0-react` (`cacheLocation="memory"`), `useApiFetch()` con `AbortController`, caché en memoria limpiada en `logout()` y cero `dangerouslySetInnerHTML`. | Evita dependencias CORS extra, impide que los preflights del navegador fallen con `401`, previene XSS por diseño y garantiza limpieza total de sesión al cambiar de rol. |
| **DT-18** | Frontend · Vistas y Formularios Resilientes | Implementación de las 10 vistas reales (3 del Panel Admin + Portal Paciente + 6 módulos clínicos/operativos) conectadas a Django y Flask con `<DataState>`, `<Pagination>`, `abortKey` por tabla, invalidación de caché al mutar y formularios controlados que **solo limpian campos tras `2xx`** (preservando todo lo escrito ante errores `422`/`403`). | Garantiza UX de jornada completa sobre 600,000 registros sin pérdida de datos al validar reglas de negocio (`RN-01` a `RN-12`) y sin renderizar HTML crudo (prevención XSS). |
| **DT-19** | UX · Catálogos y Auto-Perfil Staff | Creación idempotente de `clinica.personal` para usuarios staff en `sincronizar_usuario_auth0` + endpoints livianos `GET /api/catalogos/pacientes` (máx. 50 con búsqueda) y `GET /api/catalogos/personal` (máx. 100) consumidos por `useCatalogos.ts`. | Elimina por completo la captura manual de UUIDs en la interfaz y permite que solicitudes como ausencias o emisión de órdenes tomen automáticamente la identidad del usuario autenticado. |
