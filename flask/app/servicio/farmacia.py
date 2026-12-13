from reglas_config import MAX_DIAS_RECETA_CONTROLADA, HORA_LIMITE_MUESTRAS_RUTINA, DIAS_ALERTA_VENCIMIENTO, PORCENTAJE_AJUSTE_FARMACIA

class Farmacia:
    def __init__(self):
        self.max_dias_receta_controlada = MAX_DIAS_RECETA_CONTROLADA
        self.hora_limite_muestras_rutina = HORA_LIMITE_MUESTRAS_RUTINA
        self.dias_alerta_vencimiento = DIAS_ALERTA_VENCIMIENTO
        self.porcentaje_ajuste_farmacia = PORCENTAJE_AJUSTE_FARMACIA

    def medicamentos_controlados(self, medicamento):
        if (medicamento.es_controlado()):
            return True
        return False