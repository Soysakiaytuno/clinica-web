# 01 · Planificación y Alcance del Sistema — Clínica

## 1. Propósito del sistema
Sistema web integral para la gestión clínica y operativa de la Clínica Ordoñez, construido con arquitectura desacoplada (React + Django + Flask + PostgreSQL + Auth0) a partir del levantamiento de requisitos con cuatro áreas reales (Laboratorio, Consulta Médica, Farmacia y Enfermería).

## 2. Estado de planificación (SDLC)
- [x] Entrevistas y evidencia recolectada (4 roles operativos).
- [x] Definición de 6 roles y matriz de restricciones.
- [x] Catálogo de 12 reglas de negocio parametrizables (`docs/REGLAS.md`).
- [x] Decisiones arquitectónicas base (`ADR-01` y `ADR-02` en `docs/DECISIONES.md`).
- [x] Modelo de datos relacional por esquemas (`clinica` y `operaciones`).
- [x] Delimitación de alcance (In-Scope / Out-of-Scope).
- [x] Backlog de Historias de Usuario (`HU-01` a `HU-10`) y Contrato de API.
- [ ] Tablero GitHub Projects con issues fechados.

## 3. Límites del alcance (In-Scope vs. Out-of-Scope)

| Módulo / Dimensión | Qué SÍ hace el sistema (Dentro del alcance) | Qué NO hace el sistema (Fuera de alcance explícito) |
| :--- | :--- | :--- |
| **1. Identidad y Acceso (Auth0 + Django)** | • Inicio de sesión único con Usuario/Contraseña, Google y GitHub.<br>• Vinculación automática por `auth0_sub` y correo en `clinica.usuarios`.<br>• Validación de JWT RS256, rol y pertenencia de recurso en cada endpoint de Django y Flask. | • Recuperación de contraseña por SMS.<br>• Autenticación multifactor (2FA) ni gestión de múltiples clínicas/sucursales. |
| **2. Consulta Médica (Django · clinica)** | • Crear consultas (`NORMAL`, `RECONSULTA` en 3–5 días, `EMERGENCIA`) y reprogramar citas fallidas (RN-02, RN-06).<br>• Leer historial completo del paciente bloqueando la edición de atenciones de otros médicos (RN-04).<br>• Emitir recetas y órdenes firmadas (RN-09) y solicitar ausencias con 7–14 días de anticipación (RN-08). | • Videollamadas o telemedicina integrada.<br>• Carga de archivos médicos pesados (radiografías DICOM, tomografías o PDFs escaneados). |
| **3. Enfermería (Flask · operaciones)** | • Registrar signos vitales de ingreso asignando prioridad de triaje (`VERDE`, `AMARILLO`, `NARANJA`, `ROJO`).<br>• Registrar ejecución de procedimientos/medicación exigiendo orden médica firmada (RN-09).<br>• Prohibir el borrado físico de registros asentados (RN-05). | • Emisión de recetas u órdenes médicas propias por parte de enfermería.<br>• Gestión de camas, internación hospitalaria prolongada o turnos de ambulancia. |
| **4. Laboratorio (Flask · operaciones)** | • Recepcionar muestras validando ventana matutina hasta las 12:00 y condiciones previas, con excepción por `es_emergencia` (RN-03).<br>• Gestionar estados (`PENDIENTE` → `TOMADA` → `EN_PROCESO` → `PEND_CONFIRMACION` → `VALIDADA` / `RECHAZADA`).<br>• Bloquear visualización directa al paciente en pruebas sensibles (VIH/VDRL/críticos) hasta confirmación médica (RN-10). | • Integración automática con máquinas analizadoras físicas (HL7/ASTM).<br>• Generación de plantillas PDF complejas con códigos QR externos. |
| **5. Farmacia (Flask · operaciones)** | • Validar vigencia máxima de 90 días en recetas controladas (RN-01) y restringir venta libre a básicos.<br>• Dispensar total o parcialmente según stock vigente (RN-12) sincronizando el estado de la receta en Django.<br>• Calcular precio aplicando porcentaje uniforme parametrizado (10 %–20 %) sin descuentos manuales (RN-11) y evaluar lotes por vencer trimestralmente (RN-07). | • Facturación electrónica tributaria (SIN/impuestos) ni pasarela de pagos con tarjeta/QR.<br>• Órdenes de compra automáticas hacia laboratorios proveedores. |
| **6. Portal del Paciente (React)** | • Ver sus propias citas, programar/reprogramar solicitud de cita y consultar sus recetas vigentes.<br>• Ver resultados de laboratorio únicamente cuando están en estado `VALIDADA` (respetando RN-10). | • Chat en tiempo real con médicos o bot de WhatsApp.<br>• Edición de diagnósticos o descarga de historial clínico completo certificado. |
| **7. Panel Admin Propio (React · 3 Vistas)** | • **Vista 1 (Usuarios y Roles):** listar usuarios, cambiar roles/estado activo y aprobar ausencias/suplencias (RN-08).<br>• **Vista 2 (Métricas):** indicadores agregados de consultas, órdenes, stock crítico/por vencer e ingresos sobre los 100k registros.<br>• **Vista 3 (Auditoría):** consulta filtrable de `clinica.auditoria_eventos` (RN-05). | • Uso del panel `/admin` nativo de Django (prohibido por rúbrica).<br>• Reportes contables avanzados o exportación masiva multi-formato. |
| **8. Requisitos No Funcionales (RNF)** | • **Volumen:** ≥100 000 registros coherentes en las 6 tablas transaccionales mediante script reproducible.<br>• **Rendimiento:** paginación, filtrado y ordenamiento en servidor con índices en PostgreSQL.<br>• **UX Jornada Completa:** estados carga/vacío/error con reintento, `AbortController`, caché sincronizada, limpieza al cambiar de rol, formularios resilientes, móvil y teclado.<br>• **Despliegue:** Docker Compose + HTTPS en 4 subdominios (dominio, admin, backend, servicios). | • Orquestación en clúster Kubernetes en producción.<br>• Soporte offline completo (PWA con sincronización local). |

## 4. Requisitos No Funcionales (RNF) obligatorios
1. **Autenticación única:** Auth0 (Usuario/Clave, Google, GitHub) con token JWT RS256 único validado en Django y Flask.
2. **Autorización estricta:** RBAC + verificación de propiedad de recurso en backend (`401` / `403`).
3. **Escalabilidad de datos:** ≥ 100 000 registros coherentes en tablas transaccionales; paginación, filtros y ordenamiento en servidor.
4. **Disponibilidad y despliegue:** Docker Compose reproducible y despliegue HTTPS en 4 subdominios.


---

## 5. Backlog de Historias de Usuario (`HU-01` a `HU-10`)

### HU-01 · Autenticación única y perfil de rol
- **Historia:** Yo como **Usuario del sistema (cualquier rol)**, quiero iniciar sesión mediante Auth0 (usuario/contraseña, Google o GitHub) y recuperar mi perfil y rol asignado, para acceder únicamente a los módulos autorizados sin manejar credenciales duplicadas.
- **Entrevista origen:** Transversal (Médico, Farmacia, Laboratorio, Enfermería)
- **Reglas vinculadas:** Control de acceso RBAC (RNF-01, RNF-02)
- **Criterios de aceptación:**
  1. **Dado** que un usuario tiene un token JWT RS256 válido emitido por Auth0, **cuando** solicita su perfil en `GET /api/me`, **entonces** el backend valida la firma contra JWKS, vincula/encuentra su registro en `clinica.usuarios` por `auth0_sub` y responde `200 OK` con su rol y estado activo.
  2. **Dado** que una petición llega sin token, con token expirado o con un rol no permitido para el recurso, **cuando** intenta acceder a un endpoint protegido en Django o Flask, **entonces** el servicio rechaza la solicitud devolviendo `401 Unauthorized` o `403 Forbidden`.

### HU-02 · Registro de consultas médicas, reconsultas y reprogramación
- **Historia:** Yo como **Médico**, quiero registrar consultas (`NORMAL`, `RECONSULTA`, `EMERGENCIA`) y reprogramar citas no realizadas, para dar continuidad al seguimiento del paciente dentro de las ventanas clínicas establecidas.
- **Entrevista origen:** Consulta Médica
- **Reglas vinculadas:** `RN-02`, `RN-06`
- **Criterios de aceptación:**
  1. **Dado** que un paciente tuvo una consulta inicial completada hace entre 3 y 5 días, **cuando** el médico registra una nueva atención vinculada mediante `consulta_origen` con tipo `RECONSULTA`, **entonces** el sistema la crea en `clinica.citas_consultas` (`201 Created`); si está fuera de la ventana de 3 a 5 días, se rechaza como reconsulta (`422`) y exige registrarla como consulta `NORMAL`.
  2. **Dado** que una cita programada no pudo realizarse (`NO_ASISTIO`), **cuando** el médico solicita reprogramarla indicando nueva fecha y hora, **entonces** el sistema marca la cita original como `REPROGRAMADA` y genera la nueva cita vinculada para asegurar su atención (`RN-06`).

### HU-03 · Consulta de historial clínico con integridad por autoría
- **Historia:** Yo como **Médico**, quiero consultar el historial clínico completo de un paciente sin poder modificar atenciones registradas por otros médicos, para tomar decisiones informadas preservando la integridad legal de cada diagnóstico.
- **Entrevista origen:** Consulta Médica
- **Reglas vinculadas:** `RN-04`
- **Criterios de aceptación:**
  1. **Dado** que un paciente posee atenciones previas de distintos médicos, **cuando** un médico consulta el historial del paciente, **entonces** recibe la lista completa paginada de consultas y diagnósticos (`200 OK`).
  2. **Dado** que una consulta fue registrada por el Médico A, **cuando** el Médico B intenta editar su diagnóstico u observaciones mediante `PATCH /api/consultas/{id}`, **entonces** el backend bloquea la modificación con `403 Forbidden` y exige registrar una nueva consulta.

### HU-04 · Emisión y firma de recetas y órdenes clínicas
- **Historia:** Yo como **Médico**, quiero emitir y firmar recetas médicas (regulares o controladas) y órdenes de laboratorio o enfermería asociadas a una consulta, para habilitar formalmente la dispensación, toma de muestras y procedimientos.
- **Entrevista origen:** Consulta Médica / Enfermería / Farmacia
- **Reglas vinculadas:** `RN-01`, `RN-09`
- **Criterios de aceptación:**
  1. **Dado** que el médico está atendiendo una consulta válida, **cuando** emite una `RecetaOrden` de tipo `RECETA` con `es_controlado = true`, **entonces** el sistema asigna automáticamente una fecha de vencimiento máxima de 90 días y registra el estado `EMITIDA` (`201 Created`).
  2. **Dado** que el médico emite una orden de tipo `LABORATORIO` o `ENFERMERIA`, **cuando** la marca como `firmada = true`, **entonces** queda habilitada para que Flask (Enfermería/Laboratorio) pueda ejecutar la toma de muestra o el procedimiento referenciando su `orden_id`.

### HU-05 · Gestión de ausencias y suplencias del personal
- **Historia:** Yo como **Médico / Personal** (y **Administrador**), quiero solicitar ausencias con la anticipación reglamentaria y asignar un suplente aprobado, para evitar cancelaciones imprevistas y garantizar cobertura de agenda.
- **Entrevista origen:** Consulta Médica
- **Reglas vinculadas:** `RN-08`
- **Criterios de aceptación:**
  1. **Dado** que un miembro del personal solicita una ausencia en `clinica.ausencias_personal`, **cuando** la fecha de inicio tiene entre 7 y 14 días (1 a 2 semanas) de anticipación, **entonces** el sistema registra la solicitud en estado `PENDIENTE` (`201 Created`); si no cumple la anticipación mínima, la rechaza con `422 Unprocessable Entity`.
  2. **Dado** que existe una ausencia en estado `PENDIENTE`, **cuando** un `ADMIN` la aprueba asignando un `suplente` activo, **entonces** el estado cambia a `APROBADA` y se registra el evento en `clinica.auditoria_eventos`.

### HU-06 · Triaje y registro de procedimientos de enfermería sin borrado físico
- **Historia:** Yo como **Personal de Enfermería**, quiero registrar signos vitales de ingreso con prioridad de triaje y ejecutar procedimientos respaldados por orden médica firmada, para atender de forma segura y mantener trazabilidad completa sin borrar registros.
- **Entrevista origen:** Enfermería
- **Reglas vinculadas:** `RN-05`, `RN-09`
- **Criterios de aceptación:**
  1. **Dado** que enfermería intenta registrar un procedimiento clínico o toma de muestra en `operaciones.procedimientos_enfermeria`, **cuando** no existe una `orden_id` válida y firmada por un médico (salvo triaje inicial), **entonces** el servicio rechaza la operación con `422 Unprocessable Entity`.
  2. **Dado** que un registro de enfermería ya fue asentado, **cuando** se intenta eliminarlo físicamente (`DELETE`), **entonces** el sistema bloquea el borrado y solo permite anularlo cambiando su estado a `ANULADO` con motivo registrado en auditoría (`RN-05`).

### HU-07 · Recepción y seguimiento de muestras de laboratorio
- **Historia:** Yo como **Personal de Laboratorio**, quiero recepcionar muestras validando el horario matutino límite y las condiciones previas (como ayuno), para asegurar la calidad analítica y dar paso inmediato a emergencias justificadas.
- **Entrevista origen:** Laboratorio
- **Reglas vinculadas:** `RN-03`, `RN-09`
- **Criterios de aceptación:**
  1. **Dado** que llega una muestra de rutina (`es_emergencia = false`) con orden médica firmada, **cuando** se registra después de las 12:00 o con `condiciones_cumplidas = false`, **entonces** el sistema la marca como `RECHAZADA` o `PENDIENTE` según protocolo indicando el motivo.
  2. **Dado** que llega una muestra marcada con `es_emergencia = true`, **cuando** se recepciona después de las 12:00, **entonces** el sistema omite la restricción horaria matutina y permite su ingreso en estado `TOMADA` / `EN_PROCESO` (`201 Created`).

### HU-08 · Doble confirmación médica para resultados de pruebas sensibles
- **Historia:** Yo como **Personal de Laboratorio / Médico**, quiero retener los resultados de pruebas sensibles (como VIH/SIDA o críticos) hasta que el médico encargado los confirme, para evitar entregas prematuras o falsos positivos al paciente.
- **Entrevista origen:** Laboratorio
- **Reglas vinculadas:** `RN-10`
- **Criterios de aceptación:**
  1. **Dado** que una muestra tiene `es_prueba_sensible = true`, **cuando** laboratorio carga el resultado, **entonces** la muestra pasa obligatoriamente a `PEND_CONFIRMACION` y permanece oculta para el portal del paciente.
  2. **Dado** que una muestra sensible está en `PEND_CONFIRMACION`, **cuando** el médico encargado registra su confirmación (`confirmado_por_medico_id`), **entonces** el estado cambia a `VALIDADA` y recién se habilita su visualización para el paciente.

### HU-09 · Dispensación total o parcial de medicamentos con ajuste parametrizado
- **Historia:** Yo como **Personal de Farmacia**, quiero dispensar medicamentos validando vigencia de recetas controladas, stock vigente y ajuste de precio parametrizado, para entregar tratamientos completos o parciales sin agotar ni vender stock vencido.
- **Entrevista origen:** Farmacia
- **Reglas vinculadas:** `RN-01`, `RN-11`, `RN-12`
- **Criterios de aceptación:**
  1. **Dado** que se presenta una receta de medicamento controlado con más de 90 días desde su emisión, **cuando** farmacia intenta dispensarla, **entonces** el sistema rechaza la dispensación (`422`) exigiendo una nueva receta (`RN-01`).
  2. **Dado** que una receta vigente requiere una cantidad mayor al stock disponible de un lote vigente (`stock_actual > 0`), **cuando** farmacia dispensa la cantidad disponible, **entonces** se descuenta el stock sin dejarlo negativo, se marca la dispensación como `PARCIAL` (`RN-12`) y se calcula `precio_final` aplicando únicamente el porcentaje parametrizable vigente (10 %–20 %) sin descuentos manuales (`RN-11`).

### HU-10 · Evaluación trimestral de lotes por vencer, panel admin y portal paciente
- **Historia:** Yo como **Personal de Farmacia / Administrador / Paciente**, quiero evaluar trimestralmente lotes próximos a vencer para separarlos de la venta, supervisar métricas y auditoría desde el panel propio, y permitir al paciente consultar sus citas, recetas y resultados validados, para garantizar control operativo y transparencia.
- **Entrevista origen:** Farmacia / Transversal
- **Reglas vinculadas:** `RN-07`, `RN-05`, `RN-10`
- **Criterios de aceptación:**
  1. **Dado** que farmacia ejecuta la evaluación trimestral de inventario (`POST /api/farmacia/lotes/evaluar-vencimiento`), **cuando** existen lotes vencidos o dentro de los próximos 90 días de vencimiento, **entonces** el sistema clasifica los vencidos como `VENCIDO` y separa los próximos a vencer (`POR_VENCER` / `SEPARADO`) excluyéndolos del stock de venta (`RN-07`).
  2. **Dado** que un `ADMIN` accede al panel administrativo propio o un `PACIENTE` accede a su portal, **cuando** consultan auditoría/métricas o sus propios resultados de laboratorio, **entonces** el admin visualiza `clinica.auditoria_eventos` con filtros paginados y el paciente solo ve sus propios registros y muestras en estado `VALIDADA`.
