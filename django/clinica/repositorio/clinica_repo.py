from django.db.models import Count, Q
from clinica.modelos import (
    AuditoriaEvento,
    AusenciaPersonal,
    CitaConsulta,
    Paciente,
    Personal,
    RecetaOrden,
    Rol,
    Usuario,
)
from clinica.repositorio.paginacion import paginar_queryset


class CitaRepo:
    def obtener_por_id(self, consulta_id):
        return (
            CitaConsulta.objects.select_related("paciente", "medico", "medico__usuario", "consulta_origen")
            .filter(id=consulta_id)
            .first()
        )

    def crear(self, **kwargs):
        return CitaConsulta.objects.create(**kwargs)

    def actualizar(self, cita, **cambios):
        for campo, valor in cambios.items():
            setattr(cita, campo, valor)
        if cambios:
            cita.save(update_fields=[*cambios.keys(), "actualizado_en"])
        return cita

    def listar(
        self,
        page=1,
        page_size=20,
        ordering="",
        paciente_id=None,
        medico_id=None,
        estado=None,
        tipo=None,
        search="",
    ):
        qs = CitaConsulta.objects.select_related("paciente", "medico", "medico__usuario")
        if paciente_id:
            qs = qs.filter(paciente_id=paciente_id)
        if medico_id:
            qs = qs.filter(medico_id=medico_id)
        if estado:
            qs = qs.filter(estado=estado.upper())
        if tipo:
            qs = qs.filter(tipo=tipo.upper())
        if search:
            qs = qs.filter(
                Q(motivo_consulta__icontains=search)
                | Q(diagnostico__icontains=search)
                | Q(paciente__nombres__icontains=search)
                | Q(paciente__apellidos__icontains=search)
            )
        return paginar_queryset(
            qs,
            page=page,
            page_size=page_size,
            ordering=ordering,
            campos_orden_permitidos=("fecha_hora_programada", "fecha_hora_atencion", "estado", "tipo", "creado_en"),
            orden_default="-fecha_hora_programada",
        )


class OrdenRepo:
    def obtener_por_id(self, orden_id):
        return RecetaOrden.objects.select_related("paciente", "medico", "consulta").filter(id=orden_id).first()

    def crear(self, **kwargs):
        return RecetaOrden.objects.create(**kwargs)

    def actualizar(self, orden, **cambios):
        for campo, valor in cambios.items():
            setattr(orden, campo, valor)
        if cambios:
            orden.save(update_fields=[*cambios.keys(), "actualizado_en"])
        return orden

    def listar(
        self,
        page=1,
        page_size=20,
        ordering="",
        paciente_id=None,
        medico_id=None,
        tipo=None,
        estado=None,
        search="",
    ):
        qs = RecetaOrden.objects.select_related("paciente", "medico", "medico__usuario")
        if paciente_id:
            qs = qs.filter(paciente_id=paciente_id)
        if medico_id:
            qs = qs.filter(medico_id=medico_id)
        if tipo:
            qs = qs.filter(tipo=tipo.upper())
        if estado:
            qs = qs.filter(estado=estado.upper())
        if search:
            qs = qs.filter(Q(descripcion__icontains=search) | Q(indicaciones__icontains=search))
        return paginar_queryset(
            qs,
            page=page,
            page_size=page_size,
            ordering=ordering,
            campos_orden_permitidos=("fecha_emision", "fecha_vencimiento", "estado", "tipo"),
            orden_default="-fecha_emision",
        )


class AusenciaRepo:
    def obtener_por_id(self, ausencia_id):
        return AusenciaPersonal.objects.select_related("personal", "personal__usuario", "suplente").filter(
            id=ausencia_id
        ).first()

    def crear(self, **kwargs):
        return AusenciaPersonal.objects.create(**kwargs)

    def actualizar(self, ausencia, **cambios):
        for campo, valor in cambios.items():
            setattr(ausencia, campo, valor)
        if cambios:
            ausencia.save(update_fields=[*cambios.keys(), "actualizado_en"])
        return ausencia

    def listar(self, page=1, page_size=20, ordering="", personal_id=None, estado=None):
        qs = AusenciaPersonal.objects.select_related(
            "personal", "personal__usuario", "suplente", "suplente__usuario"
        )
        if personal_id:
            qs = qs.filter(personal_id=personal_id)
        if estado:
            qs = qs.filter(estado=estado.upper())
        return paginar_queryset(
            qs,
            page=page,
            page_size=page_size,
            ordering=ordering,
            campos_orden_permitidos=("fecha_inicio", "fecha_fin", "estado", "solicitado_en"),
            orden_default="-fecha_inicio",
        )


class AuditoriaRepo:
    def crear_evento(self, **kwargs):
        return AuditoriaEvento.objects.create(**kwargs)

    def listar(self, page=1, page_size=20, ordering="", entidad=None, accion=None, usuario_id=None, search=""):
        qs = AuditoriaEvento.objects.select_related("usuario")
        if entidad:
            qs = qs.filter(entidad__iexact=entidad)
        if accion:
            qs = qs.filter(accion__iexact=accion)
        if usuario_id:
            qs = qs.filter(usuario_id=usuario_id)
        if search:
            qs = qs.filter(Q(motivo__icontains=search) | Q(entidad__icontains=search))
        return paginar_queryset(
            qs,
            page=page,
            page_size=page_size,
            ordering=ordering,
            campos_orden_permitidos=("creado_en", "entidad", "accion"),
            orden_default="-creado_en",
        )


class AdminRepo:
    def listar_usuarios(self, page=1, page_size=20, ordering="", rol=None, activo=None, search=""):
        qs = Usuario.objects.select_related("rol")
        if rol:
            qs = qs.filter(rol__nombre__iexact=rol)
        if activo is not None:
            qs = qs.filter(activo=activo)
        if search:
            qs = qs.filter(Q(email__icontains=search) | Q(nombre_completo__icontains=search))
        return paginar_queryset(
            qs,
            page=page,
            page_size=page_size,
            ordering=ordering,
            campos_orden_permitidos=("creado_en", "email", "nombre_completo", "activo"),
            orden_default="-creado_en",
        )

    def obtener_usuario_por_id(self, usuario_id):
        return Usuario.objects.select_related("rol").filter(id=usuario_id).first()

    def actualizar_usuario(self, usuario, rol_nombre=None, activo=None):
        campos = []
        if rol_nombre:
            rol = Rol.objects.filter(nombre=rol_nombre.upper()).first()
            if rol is None:
                raise ValueError(f"Rol desconocido: '{rol_nombre}'.")
            usuario.rol = rol
            campos.append("rol")
        if activo is not None:
            usuario.activo = bool(activo)
            campos.append("activo")
        if campos:
            usuario.save(update_fields=[*campos, "actualizado_en"])
        return usuario

    def obtener_metricas(self) -> dict:
        citas_por_estado = dict(
            CitaConsulta.objects.values_list("estado").annotate(total=Count("id"))
        )
        ordenes_por_tipo = dict(
            RecetaOrden.objects.values_list("tipo").annotate(total=Count("id"))
        )
        return {
            "totales": {
                "usuarios": Usuario.objects.count(),
                "pacientes": Paciente.objects.count(),
                "personal": Personal.objects.count(),
                "citas_consultas": CitaConsulta.objects.count(),
                "recetas_ordenes": RecetaOrden.objects.count(),
                "auditoria_eventos": AuditoriaEvento.objects.count(),
                "ausencias_pendientes": AusenciaPersonal.objects.filter(estado="PENDIENTE").count(),
            },
            "citas_por_estado": citas_por_estado,
            "ordenes_por_tipo": ordenes_por_tipo,
        }

    def obtener_perfil_paciente_por_usuario(self, usuario_id):
        return Paciente.objects.filter(usuario_id=usuario_id).first()

    def obtener_perfil_personal_por_usuario(self, usuario_id):
        return Personal.objects.filter(usuario_id=usuario_id).first()
