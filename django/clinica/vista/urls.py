from django.urls import path
from clinica.vista.admin_views import (
    admin_auditoria,
    admin_metricas,
    admin_usuario_actualizar,
    admin_usuarios_lista,
    paciente_resumen,
)
from clinica.vista.ausencias_views import ausencia_resolver, ausencias_coleccion
from clinica.vista.auth_views import validar_usuario
from clinica.vista.catalogos_views import catalogo_pacientes, catalogo_personal
from clinica.vista.citas_views import (
    cita_anular,
    cita_detalle,
    cita_reprogramar,
    citas_coleccion,
    crear_reconsulta_view,
    ordenes_coleccion,
)
from clinica.vista.health import health_check
from clinica.vista.internal_views import actualizar_estado_receta_interno

urlpatterns = [
    path("health", health_check, name="health-check"),
    path("auth/me", validar_usuario, name="auth-usuario"),
    # Catálogos ligeros para selectores del frontend
    path("catalogos/pacientes", catalogo_pacientes, name="catalogo-pacientes"),
    path("catalogos/personal", catalogo_personal, name="catalogo-personal"),
    # Consultas, citas, reconsultas y órdenes
    path("citas", citas_coleccion, name="citas-coleccion"),
    path("citas/<uuid:consulta_id>", cita_detalle, name="cita-detalle"),
    path("citas/<uuid:consulta_id>/anular", cita_anular, name="cita-anular"),
    path("citas/<uuid:consulta_id>/reprogramar", cita_reprogramar, name="cita-reprogramar"),
    path("reconsultas", crear_reconsulta_view, name="reconsultas-crear"),
    path("ordenes", ordenes_coleccion, name="ordenes-coleccion"),
    # Ausencias
    path("ausencias", ausencias_coleccion, name="ausencias-coleccion"),
    path("ausencias/<uuid:ausencia_id>/resolver", ausencia_resolver, name="ausencia-resolver"),
    # Panel Admin propio y Portal Paciente
    path("admin/usuarios", admin_usuarios_lista, name="admin-usuarios"),
    path("admin/usuarios/<uuid:usuario_id>", admin_usuario_actualizar, name="admin-usuario-actualizar"),
    path("admin/metricas", admin_metricas, name="admin-metricas"),
    path("admin/auditoria", admin_auditoria, name="admin-auditoria"),
    path("paciente/resumen", paciente_resumen, name="paciente-resumen"),
    # Sincronización interna Flask -> Django
    path(
        "internal/recetas/<uuid:receta_id>/estado",
        actualizar_estado_receta_interno,
        name="internal-receta-estado",
    ),
]
