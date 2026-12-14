# Especificaciones Técnicas, Modelo de Datos y Contrato de API — Clínica Ordoñez

---

## 1. Diagrama Entidad-Relación (PostgreSQL · Esquemas `clinica` y `operaciones`)

- Las líneas continuas (`--`) representan **llaves foráneas físicas** dentro del mismo esquema.
- Las líneas punteadas (`..`) representan **referencias lógicas por UUID** entre `operaciones` y `clinica` (sin FK física cruzada, según `ADR-01`).

```mermaid
erDiagram
    CLINICA_ROLES {
        uuid id PK
        varchar nombre UK
        text descripcion
        timestamptz creado_en
    }

    CLINICA_USUARIOS {
        uuid id PK
        varchar auth0_sub UK
        varchar email UK
        varchar nombre_completo
        uuid rol_id FK
        boolean activo
        timestamptz creado_en
        timestamptz actualizado_en
    }

    CLINICA_PACIENTES {
        uuid id PK
        uuid usuario_id FK "nullable, unique"
        varchar documento_identidad UK
        varchar nombres
        varchar apellidos
        date fecha_nacimiento
        varchar telefono
        text direccion
        varchar grupo_sanguineo
        text alergias
        boolean activo
        timestamptz creado_en
        timestamptz actualizado_en
    }

    CLINICA_PERSONAL {
        uuid id PK
        uuid usuario_id FK "unique"
        varchar matricula_profesional UK "nullable"
        varchar especialidad
        varchar area
        varchar telefono
        boolean activo
        timestamptz creado_en
        timestamptz actualizado_en
    }

    CLINICA_AUSENCIAS_PERSONAL {
        uuid id PK
        uuid personal_id FK
        uuid suplente_id FK "nullable"
        date fecha_inicio
        date fecha_fin
        text motivo
        varchar estado
        timestamptz solicitado_en
        timestamptz actualizado_en
    }

    CLINICA_CITAS_CONSULTAS {
        uuid id PK
        uuid paciente_id FK
        uuid medico_id FK
        uuid consulta_origen_id FK "self-FK nullable"
        varchar tipo
        varchar estado
        timestamptz fecha_hora_programada
        timestamptz fecha_hora_atencion "nullable"
        text motivo_consulta
        text diagnostico
        text observaciones
        timestamptz creado_en
        timestamptz actualizado_en
    }

    CLINICA_RECETAS_ORDENES {
        uuid id PK
        uuid consulta_id FK
        uuid paciente_id FK
        uuid medico_id FK
        varchar tipo
        boolean es_controlado
        boolean firmada
        varchar estado
        text descripcion
        text indicaciones
        timestamptz fecha_emision
        date fecha_vencimiento "nullable"
        timestamptz actualizado_en
    }

    CLINICA_AUDITORIA_EVENTOS {
        uuid id PK
        uuid usuario_id FK "nullable"
        varchar entidad
        uuid entidad_id "nullable"
        varchar accion
        text motivo
        jsonb detalle_json
        timestamptz creado_en
    }

    OPERACIONES_LOTES_FARMACIA {
        uuid id PK
        varchar codigo_lote UK
        varchar medicamento_nombre
        boolean es_controlado
        boolean es_venta_libre
        int stock_actual
        numeric precio_unitario
        date fecha_vencimiento
        varchar estado
        timestamptz creado_en
        timestamptz actualizado_en
    }

    OPERACIONES_DISPENSACIONES {
        uuid id PK
        uuid orden_id "UUID logico nullable"
        uuid paciente_id "UUID logico nullable"
        uuid lote_id FK
        int cantidad
        numeric precio_base
        numeric porcentaje_ajuste
        numeric precio_final
        varchar estado
        uuid dispensado_por_id "UUID logico nullable"
        text observaciones
        timestamptz dispensado_en
    }

    OPERACIONES_MUESTRAS_LAB {
        uuid id PK
        uuid orden_id "UUID logico not null"
        uuid paciente_id "UUID logico nullable"
        varchar tipo_muestra
        boolean es_emergencia
        boolean es_prueba_sensible
        boolean condiciones_cumplidas
        varchar estado
        text resultado
        uuid confirmado_por_medico_id "UUID logico nullable"
        timestamptz recibida_en
        timestamptz actualizado_en
    }

    OPERACIONES_PROCEDIMIENTOS_ENFERMERIA {
        uuid id PK
        uuid orden_id "UUID logico nullable"
        uuid paciente_id "UUID logico not null"
        uuid enfermero_id "UUID logico nullable"
        varchar tipo_procedimiento
        varchar prioridad_triaje "nullable"
        jsonb signos_vitales_json "nullable"
        text observaciones
        varchar estado
        timestamptz realizado_en
        timestamptz actualizado_en
    }

    CLINICA_ROLES ||--o{ CLINICA_USUARIOS : "asigna rol"
    CLINICA_USUARIOS ||--o| CLINICA_PACIENTES : "perfil paciente"
    CLINICA_USUARIOS ||--o| CLINICA_PERSONAL : "perfil personal"
    CLINICA_USUARIOS ||--o{ CLINICA_AUDITORIA_EVENTOS : "registra evento"
    CLINICA_PERSONAL ||--o{ CLINICA_AUSENCIAS_PERSONAL : "solicita ausencia"
    CLINICA_PERSONAL ||--o{ CLINICA_AUSENCIAS_PERSONAL : "cubre como suplente"
    CLINICA_PACIENTES ||--o{ CLINICA_CITAS_CONSULTAS : "tiene citas"
    CLINICA_PERSONAL ||--o{ CLINICA_CITAS_CONSULTAS : "atiende"
    CLINICA_CITAS_CONSULTAS ||--o{ CLINICA_CITAS_CONSULTAS : "consulta_origen"
    CLINICA_CITAS_CONSULTAS ||--o{ CLINICA_RECETAS_ORDENES : "genera"
    CLINICA_PACIENTES ||--o{ CLINICA_RECETAS_ORDENES : "recibe"
    CLINICA_PERSONAL ||--o{ CLINICA_RECETAS_ORDENES : "emite"
    OPERACIONES_LOTES_FARMACIA ||--o{ OPERACIONES_DISPENSACIONES : "descuenta stock"
    CLINICA_RECETAS_ORDENES ||..o{ OPERACIONES_DISPENSACIONES : "orden_id (logica)"
    CLINICA_RECETAS_ORDENES ||..o{ OPERACIONES_MUESTRAS_LAB : "orden_id (logica)"
    CLINICA_RECETAS_ORDENES ||..o{ OPERACIONES_PROCEDIMIENTOS_ENFERMERIA : "orden_id (logica)"
    CLINICA_PACIENTES ||..o{ OPERACIONES_PROCEDIMIENTOS_ENFERMERIA : "paciente_id (logica)"
```

---

## 2. Contrato de API REST

### Convenciones generales
- **Autenticación:** Header `Authorization: Bearer <JWT_RS256_AUTH0>` en todos los endpoints excepto `/api/health`.
- **Paginación/Filtros en listados:** Query params estándar `?page=1&page_size=20&ordering=...`.
- **Códigos HTTP estándar:**
  - `200 OK`: Consulta o actualización exitosa.
  - `201 Created`: Recurso creado correctamente.
  - `400 Bad Request`: Error de formato o campos requeridos faltantes.
  - `401 Unauthorized`: Token ausente, expirado o firma RS256 inválida.
  - `403 Forbidden`: Rol no autorizado o intento de modificar recurso de otro usuario/médico.
  - `422 Unprocessable Entity`: Violación de una regla de negocio (`RN-01` a `RN-12`).

### 2.1 Servicio Django (`http://localhost:8000` · Esquema `clinica`)

| Método | Endpoint | Roles autorizados | Payload JSON esperado (ejemplo) | Códigos HTTP |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/health` | Público | *(sin cuerpo)* | `200`, `503` |
| `GET` | `/api/auth/me` | Todos autenticados (6 roles) | *(sin cuerpo; sincroniza `auth0_sub`/email y devuelve `{id, email, nombre_completo, rol, activo}`)* | `200`, `401`, `403` |
| `GET` | `/api/pacientes` | `ADMIN`, `MEDICO`, `ENFERMERIA` | *(query: `search`, `page`, `page_size`)* | `200`, `401`, `403` |
| `POST` | `/api/pacientes` | `ADMIN`, `MEDICO`, `ENFERMERIA` | `{"documento_identidad":"1234567","nombres":"Ana","apellidos":"Lopez","fecha_nacimiento":"1995-04-10","grupo_sanguineo":"O+"}` | `201`, `400`, `401`, `403` |
| `GET` | `/api/citas` | `ADMIN`, `MEDICO`, `ENFERMERIA`, `PACIENTE` *(propias)* | *(query: `paciente_id`, `medico_id`, `estado`, `tipo`, `search`, `page`, `page_size`, `ordering`)* | `200`, `401`, `403` |
| `POST` | `/api/citas` | `ADMIN`, `MEDICO`, `ENFERMERIA`, `PACIENTE` | `{"paciente_id":"<uuid>","medico_id":"<uuid>","tipo":"NORMAL","fecha_hora_programada":"2026-05-10T09:00:00Z","motivo_consulta":"Control"}` | `201`, `400`, `401`, `403`, `422` |
| `PATCH` | `/api/citas/{id}` | `MEDICO` *(solo autor, RN-04)*, `ADMIN` | `{"estado":"COMPLETADA","diagnostico":"Faringitis leve","observaciones":"Reposo"}` | `200`, `400`, `401`, `403`, `422` |
| `POST` | `/api/citas/{id}/anular` | `MEDICO`, `ADMIN` | `{"motivo":"Paciente canceló asistencia"}` | `200`, `401`, `403`, `422` |
| `POST` | `/api/citas/{id}/reprogramar` | `MEDICO`, `PACIENTE`, `ADMIN` | `{"fecha_hora_programada":"2026-05-15T10:30:00Z","motivo":"No asistió"}` | `201`, `400`, `401`, `403`, `422` |
| `POST` | `/api/reconsultas` | `MEDICO`, `ADMIN` | `{"consulta_origen_id":"<uuid>","medico_id":"<uuid>","fecha_hora_programada":"2026-05-14T10:00:00Z","motivo_consulta":"Seguimiento"}` | `201`, `400`, `401`, `403`, `422` |
| `GET` | `/api/ordenes` | `ADMIN`, `MEDICO`, `FARMACIA`, `LABORATORIO`, `ENFERMERIA`, `PACIENTE` *(propias)* | *(query: `paciente_id`, `tipo`, `estado`, `search`, `page`, `page_size`, `ordering`)* | `200`, `401`, `403` |
| `POST` | `/api/ordenes` | `MEDICO`, `ADMIN` | `{"consulta_id":"<uuid>","paciente_id":"<uuid>","tipo":"RECETA","es_controlado":true,"firmada":true,"descripcion":"Clonazepam 0.5mg"}` | `201`, `400`, `401`, `403`, `422` |
| `GET` | `/api/paciente/resumen` | `PACIENTE` | *(sin cuerpo; devuelve perfil, citas y órdenes recientes propias)* | `200`, `401`, `403`, `404` |
| `PATCH` | `/api/internal/recetas/{id}/estado` | Interno (`X-Internal-Service-Key`) | `{"estado":"COMPLETADA","motivo":"Dispensación COMPLETA desde farmacia"}` | `200`, `401`, `404`, `422` |
| `POST` | `/api/ausencias` | `MEDICO`, `ENFERMERIA`, `LABORATORIO`, `FARMACIA` | `{"fecha_inicio":"2026-06-01","fecha_fin":"2026-06-05","motivo":"Congreso medico"}` | `201`, `400`, `401`, `403`, `422` |
| `PATCH` | `/api/ausencias/{id}/resolver` | `ADMIN` | `{"estado":"APROBADA","suplente_id":"<uuid>"}` | `200`, `400`, `401`, `403`, `422` |
| `GET` | `/api/admin/usuarios` | `ADMIN` | *(query: `rol`, `activo`, `page`)* | `200`, `401`, `403` |
| `PATCH` | `/api/admin/usuarios/{id}` | `ADMIN` | `{"rol_id":"<uuid>","activo":true}` | `200`, `400`, `401`, `403` |
| `GET` | `/api/admin/auditoria` | `ADMIN` | *(query: `entidad`, `accion`, `usuario_id`, `page`)* | `200`, `401`, `403` |
| `GET` | `/api/admin/metricas` | `ADMIN` | *(sin cuerpo)* | `200`, `401`, `403` |

### 2.2 Servicio Flask (`http://localhost:5000` · Esquema `operaciones`)

| Método | Endpoint | Roles autorizados | Payload JSON esperado (ejemplo) | Códigos HTTP |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/health` | Público | *(sin cuerpo)* | `200`, `503` |
| `POST` | `/api/farmacia/validar-simulacion` | `FARMACIA` | `{"fecha_emision":"2026-10-01","es_controlado":true,"precio_base":"100.00","cantidad":2}` | `200`, `401`, `403` |
| `GET` | `/api/farmacia/lotes` | `FARMACIA`, `ADMIN` | *(query: `estado`, `medicamento`, `page`)* | `200`, `401`, `403` |
| `POST` | `/api/farmacia/lotes` | `FARMACIA`, `ADMIN` | `{"codigo_lote":"LOT-2026-01","medicamento_nombre":"Amoxicilina 500mg","es_controlado":false,"es_venta_libre":false,"stock_actual":120,"precio_unitario":"12.50","fecha_vencimiento":"2027-01-31"}` | `201`, `400`, `401`, `403` |
| `POST` | `/api/farmacia/lotes/evaluar-vencimiento` | `FARMACIA`, `ADMIN` | `{"dias_alerta":90}` | `200`, `401`, `403` |
| `GET` | `/api/farmacia/dispensaciones` | `FARMACIA`, `ADMIN` | *(query: `estado`, `orden_id`, `paciente_id`, `page`, `page_size`, `ordering`)* | `200`, `401`, `403` |
| `POST` | `/api/farmacia/dispensaciones` | `FARMACIA` | `{"orden_id":"<uuid|null>","paciente_id":"<uuid|null>","lote_id":"<uuid>","cantidad_solicitada":10,"cantidad_entregada":6,"observaciones":"Entrega parcial"}` | `201`, `400`, `401`, `403`, `422` |
| `GET` | `/api/laboratorio/muestras` | `LABORATORIO`, `MEDICO`, `ADMIN`, `PACIENTE` *(filtra sensibles no validadas)* | *(query: `estado`, `paciente_id`, `search`, `page`, `page_size`, `ordering`)* | `200`, `401`, `403` |
| `GET` | `/api/laboratorio/muestras/{id}` | `LABORATORIO`, `MEDICO`, `ADMIN`, `PACIENTE` *(RN-10)* | *(sin cuerpo)* | `200`, `401`, `403`, `404` |
| `POST` | `/api/laboratorio/muestras` | `LABORATORIO` | `{"orden_id":"<uuid>","paciente_id":"<uuid>","tipo_muestra":"Sangre - Hemograma","es_emergencia":false,"es_prueba_sensible":false,"condiciones_cumplidas":true}` | `201`, `400`, `401`, `403`, `422` |
| `PATCH` | `/api/laboratorio/muestras/{id}` | `LABORATORIO`, `MEDICO` *(confirmación RN-10)* | `{"estado":"PEND_CONFIRMACION","resultado":"Reactivo - requiere confirmacion"}` | `200`, `400`, `401`, `403`, `422` |
| `GET` | `/api/enfermeria/procedimientos` | `ENFERMERIA`, `MEDICO`, `ADMIN` | *(query: `paciente_id`, `prioridad_triaje`, `estado`, `page`)* | `200`, `401`, `403` |
| `POST` | `/api/enfermeria/procedimientos` | `ENFERMERIA` | `{"orden_id":"<uuid|null>","paciente_id":"<uuid>","tipo_procedimiento":"Triaje inicial","prioridad_triaje":"AMARILLO","signos_vitales_json":{"pa":"120/80","fc":78,"temp":36.7}}` | `201`, `400`, `401`, `403`, `422` |
| `PATCH` | `/api/enfermeria/procedimientos/{id}/anular` | `ENFERMERIA`, `ADMIN` | `{"motivo":"Registro duplicado por error de digitacion"}` | `200`, `400`, `401`, `403`, `422` |

---

## 3. Matriz de Trazabilidad (Verificada con `pytest` · 29 tests)

| Entrevista | HU | Regla / Rol | Endpoint | Test unitario verificado (`test/`) |
| :--- | :--- | :--- | :--- | :--- |
| Transversal | `HU-01` | RBAC + JWT RS256 / Todos | `GET /api/auth/me` | Verificado en vivo (`401`/`403`) + `seed_roles` |
| Consulta Médica | `HU-02` | `RN-02`, `RN-06` / `MEDICO` | `POST /api/consultas`, `POST /api/consultas/{id}/reprogramar` | `test_django_reglas.py::test_rn02_*`, `test_rn06_*` |
| Consulta Médica | `HU-03` | `RN-04` / `MEDICO` | `GET /api/consultas`, `PATCH /api/consultas/{id}` | `test_django_reglas.py::test_rn04_*` |
| Consulta Médica / Enf. / Farm. | `HU-04` | `RN-01`, `RN-09` / `MEDICO` | `POST /api/recetas-ordenes` | `test_flask_farmacia_enfermeria.py::test_rn01_*`, `test_rn09_*` |
| Consulta Médica | `HU-05` | `RN-08` / `MEDICO`, `ADMIN` | `POST /api/ausencias`, `PATCH /api/ausencias/{id}/resolver` | `test_django_reglas.py::test_rn08_*` |
| Enfermería | `HU-06` | `RN-05`, `RN-09` / `ENFERMERIA` | `POST /api/enfermeria/procedimientos`, `PATCH /api/enfermeria/procedimientos/{id}/anular` | `test_flask_farmacia_enfermeria.py::test_rn09_*`, `test_rn05_*` |
| Laboratorio | `HU-07` | `RN-03`, `RN-09` / `LABORATORIO` | `POST /api/laboratorio/muestras` | `test_flask_laboratorio.py::test_rn03_*`, `test_rn09_*` |
| Laboratorio | `HU-08` | `RN-10` / `LABORATORIO`, `MEDICO`, `PACIENTE` | `PATCH /api/laboratorio/muestras/{id}`, `GET /api/laboratorio/muestras` | `test_flask_laboratorio.py::test_rn10_*` |
| Farmacia | `HU-09` | `RN-01`, `RN-11`, `RN-12` / `FARMACIA` | `POST /api/farmacia/dispensaciones` | `test_flask_farmacia_enfermeria.py::test_rn01_*`, `test_rn11_*`, `test_rn12_*` |
| Farmacia / Transversal | `HU-10` | `RN-07`, `RN-05`, `RN-10` / `FARMACIA`, `ADMIN`, `PACIENTE` | `POST /api/farmacia/lotes/evaluar-vencimiento`, `GET /api/admin/auditoria` | `test_flask_farmacia_enfermeria.py::test_rn07_*`, `test_django_reglas.py::test_rn05_*` |
