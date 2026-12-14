from app.servicio.excepciones import RecursoNoEncontradoError, ReglaNegocioError, PermisoDenegadoError
from app.servicio.reglas_config import (
    TRANSICIONES_MUESTRA,
    HORA_LIMITE_MUESTRAS,
    RelojSistema,
    validar_transicion,
)

def recepcionar_muestra(muestra_repo,orden_id, tipo_muestra, orden_firmada=False, paciente_id=None, es_emergencia=False, es_prueba_sensible=False, condiciones_cumplidas=True, reloj=None):
    if orden_id is None or not orden_firmada:
        raise ReglaNegocioError("El ID de la orden es obligatorio para recepcionar una muestra.")
    ahora = (reloj or RelojSistema()).ahora() 
    if not es_emergencia and (ahora.hour >= HORA_LIMITE_MUESTRAS or not condiciones_cumplidas):    
        raise ReglaNegocioError("No se puede recepcionar la muestra: fuera de horario o condiciones no cumplidas.")
    return muestra_repo.crear(
    orden_id=orden_id,
    paciente_id=paciente_id,
    tipo_muestra=tipo_muestra,
    es_emergencia=es_emergencia,
    es_prueba_sensible=es_prueba_sensible,
    condiciones_cumplidas=condiciones_cumplidas,
    estado="TOMADA",
    recibida_en=ahora,
    )

def actualizar_estado_muestra(muestra_repo, muestra_id, nuevo_estado, resultado=None, confirmado_por_medico_id=None):
    muestra = muestra_repo.obtener_por_id(muestra_id)
    if muestra is None:
        raise RecursoNoEncontradoError(f"Muestra con ID {muestra_id} no encontrada.")
    validar_transicion(muestra.estado, nuevo_estado, TRANSICIONES_MUESTRA, "MuestraLab")
    
    if muestra.es_prueba_sensible and nuevo_estado == "VALIDADA":
        if (confirmado_por_medico_id or muestra.confirmado_por_medico_id) is None:
            raise ReglaNegocioError("Se requiere confirmación médica para validar una muestra sensible (RN-10).")

    cambios = {"estado": nuevo_estado}
    if resultado is not None:
        cambios["resultado"] = resultado
    if confirmado_por_medico_id is not None:
        cambios["confirmado_por_medico_id"] = confirmado_por_medico_id

    return muestra_repo.actualizar(muestra, **cambios)

def verificar_visibilidad_muestra(muestra, rol_usuario: str):
    if rol_usuario.upper() == "PACIENTE" and muestra.es_prueba_sensible:
        if muestra.confirmado_por_medico_id is None or muestra.estado != "VALIDADA":
            raise PermisoDenegadoError(
                "El resultado sensible no está disponible para el paciente hasta confirmación médica (RN-10)."
            )