import uuid
from sqlalchemy import desc, or_, select
from app.modelos import (
    Dispensacion,
    LoteFarmacia,
    MuestraLab,
    ProcedimientoEnfermeria,
    db,
)
from app.repositorio.paginacion import paginar_select


def _a_uuid(valor):
    if valor is None or isinstance(valor, uuid.UUID):
        return valor
    return uuid.UUID(str(valor))


class LoteRepo:
    def obtener_por_id(self, lote_id):
        return db.session.get(LoteFarmacia, _a_uuid(lote_id))

    def listar_todos(self):
        return list(db.session.scalars(select(LoteFarmacia)).all())

    def crear(self, **kwargs):
        lote = LoteFarmacia(**kwargs)
        db.session.add(lote)
        db.session.commit()
        return lote

    def actualizar_estado(self, lote, nuevo_estado: str):
        lote.estado = nuevo_estado
        db.session.commit()
        return lote

    def descontar_stock(self, lote, cantidad: int):
        lote.stock_actual -= cantidad
        db.session.flush()
        return lote

    def listar(self, page=1, page_size=20, ordering="", estado=None, search="", es_controlado=None):
        stmt = select(LoteFarmacia)
        if estado:
            stmt = stmt.where(LoteFarmacia.estado == estado.upper())
        if es_controlado is not None:
            stmt = stmt.where(LoteFarmacia.es_controlado == es_controlado)
        if search:
            patron = f"%{search}%"
            stmt = stmt.where(
                or_(
                    LoteFarmacia.medicamento_nombre.ilike(patron),
                    LoteFarmacia.codigo_lote.ilike(patron),
                )
            )
        return paginar_select(
            stmt,
            page=page,
            page_size=page_size,
            ordering=ordering,
            mapa_orden={
                "fecha_vencimiento": LoteFarmacia.fecha_vencimiento,
                "stock_actual": LoteFarmacia.stock_actual,
                "precio_unitario": LoteFarmacia.precio_unitario,
                "medicamento_nombre": LoteFarmacia.medicamento_nombre,
                "estado": LoteFarmacia.estado,
            },
            orden_default=LoteFarmacia.fecha_vencimiento,
        )


class DispensacionRepo:
    def crear(self, **kwargs):
        for campo in ("orden_id", "paciente_id", "lote_id", "dispensado_por_id"):
            if campo in kwargs and kwargs[campo] is not None:
                kwargs[campo] = _a_uuid(kwargs[campo])
        disp = Dispensacion(**kwargs)
        db.session.add(disp)
        db.session.commit()
        return disp

    def listar(self, page=1, page_size=20, ordering="", estado=None, orden_id=None, paciente_id=None):
        stmt = select(Dispensacion)
        if estado:
            stmt = stmt.where(Dispensacion.estado == estado.upper())
        if orden_id:
            stmt = stmt.where(Dispensacion.orden_id == _a_uuid(orden_id))
        if paciente_id:
            stmt = stmt.where(Dispensacion.paciente_id == _a_uuid(paciente_id))
        return paginar_select(
            stmt,
            page=page,
            page_size=page_size,
            ordering=ordering,
            mapa_orden={
                "dispensado_en": Dispensacion.dispensado_en,
                "precio_final": Dispensacion.precio_final,
                "estado": Dispensacion.estado,
            },
            orden_default=desc(Dispensacion.dispensado_en),
        )


class MuestraRepo:
    def obtener_por_id(self, muestra_id):
        return db.session.get(MuestraLab, _a_uuid(muestra_id))

    def crear(self, **kwargs):
        for campo in ("orden_id", "paciente_id", "confirmado_por_medico_id"):
            if campo in kwargs and kwargs[campo] is not None:
                kwargs[campo] = _a_uuid(kwargs[campo])
        muestra = MuestraLab(**kwargs)
        db.session.add(muestra)
        db.session.commit()
        return muestra

    def actualizar(self, muestra, **cambios):
        if "confirmado_por_medico_id" in cambios and cambios["confirmado_por_medico_id"] is not None:
            cambios["confirmado_por_medico_id"] = _a_uuid(cambios["confirmado_por_medico_id"])
        for campo, valor in cambios.items():
            setattr(muestra, campo, valor)
        db.session.commit()
        return muestra

    def listar(
        self,
        page=1,
        page_size=20,
        ordering="",
        estado=None,
        paciente_id=None,
        search="",
        solo_visibles_paciente=False,
    ):
        stmt = select(MuestraLab)
        if estado:
            stmt = stmt.where(MuestraLab.estado == estado.upper())
        if paciente_id:
            stmt = stmt.where(MuestraLab.paciente_id == _a_uuid(paciente_id))
        if search:
            stmt = stmt.where(MuestraLab.tipo_muestra.ilike(f"%{search}%"))
        if solo_visibles_paciente:
            # RN-10: el paciente solo ve pruebas no sensibles o sensibles ya confirmadas y validadas
            stmt = stmt.where(
                or_(
                    MuestraLab.es_prueba_sensible.is_(False),
                    (MuestraLab.estado == "VALIDADA")
                    & (MuestraLab.confirmado_por_medico_id.is_not(None)),
                )
            )
        return paginar_select(
            stmt,
            page=page,
            page_size=page_size,
            ordering=ordering,
            mapa_orden={
                "recibida_en": MuestraLab.recibida_en,
                "estado": MuestraLab.estado,
                "tipo_muestra": MuestraLab.tipo_muestra,
            },
            orden_default=desc(MuestraLab.recibida_en),
        )


class ProcedimientoRepo:
    def obtener_por_id(self, proc_id):
        return db.session.get(ProcedimientoEnfermeria, _a_uuid(proc_id))

    def crear(self, **kwargs):
        for campo in ("orden_id", "paciente_id", "enfermero_id"):
            if campo in kwargs and kwargs[campo] is not None:
                kwargs[campo] = _a_uuid(kwargs[campo])
        proc = ProcedimientoEnfermeria(**kwargs)
        db.session.add(proc)
        db.session.commit()
        return proc

    def actualizar(self, proc, **cambios):
        for campo, valor in cambios.items():
            setattr(proc, campo, valor)
        db.session.commit()
        return proc

    def listar(
        self,
        page=1,
        page_size=20,
        ordering="",
        paciente_id=None,
        prioridad_triaje=None,
        estado=None,
        search="",
    ):
        stmt = select(ProcedimientoEnfermeria)
        if paciente_id:
            stmt = stmt.where(ProcedimientoEnfermeria.paciente_id == _a_uuid(paciente_id))
        if prioridad_triaje:
            stmt = stmt.where(
                ProcedimientoEnfermeria.prioridad_triaje == prioridad_triaje.upper()
            )
        if estado:
            stmt = stmt.where(ProcedimientoEnfermeria.estado == estado.upper())
        if search:
            stmt = stmt.where(ProcedimientoEnfermeria.tipo_procedimiento.ilike(f"%{search}%"))
        return paginar_select(
            stmt,
            page=page,
            page_size=page_size,
            ordering=ordering,
            mapa_orden={
                "realizado_en": ProcedimientoEnfermeria.realizado_en,
                "prioridad_triaje": ProcedimientoEnfermeria.prioridad_triaje,
                "estado": ProcedimientoEnfermeria.estado,
            },
            orden_default=desc(ProcedimientoEnfermeria.realizado_en),
        )
