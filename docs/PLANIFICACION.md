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
- [ ] Backlog de Historias de Usuario (`HU-01` a `HU-10`) y Contrato de API.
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