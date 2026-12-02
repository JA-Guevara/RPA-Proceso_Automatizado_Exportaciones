import logging
from datetime import datetime
from application.use_cases.procesar_datos import PreparadorDatos

logger = logging.getLogger(__name__)

class PreparadorDeContextos:
    def __init__(self):
        self.preparar_datos = PreparadorDatos()

    def preparar(self, registro: dict, lista: str) -> tuple[dict, int, str]:
        contexto = {}

        id_sharepoint = registro.get("id_sharepoint")
        if not id_sharepoint:
            logger.warning("⚠️ Registro sin id_sharepoint, se ignorará.")
            return {}, None, lista

        # Campos base de migración
        contexto["id_migracion"] = registro.get("id_migracion")
        contexto["numero_linea"] = str(registro.get("numero_linea", "")).strip()
        contexto["id_tipo_lista"] = registro.get("id_tipo_lista")
        contexto["nombre_lista"] = registro.get("nombre_lista")
        contexto["id_tipo_baja"] = registro.get("id_tipo_baja")
        contexto["nombre_tipo_baja"] = registro.get("nombre_tipo_baja")
        contexto["id_estado"] = registro.get("id_estado")
        contexto["nombre_estado"] = registro.get("nombre_estado")
        contexto["lote"] = registro.get("lote")

        # Migración detalle
        contexto["id_detalle_migracion"] = registro.get("id_detalle_migracion")
        contexto["id_detalle"] = registro.get("id_detalle_migracion") or registro.get("id_detalle")
        contexto["estado_exportacion"] = registro.get("estado_exportacion")

        # 🔹 Normalizar fechas antes de agregarlas
        contexto["fecha_hora_inicio_rpa"] = self.preparar_datos._normalizar_fecha(registro.get("fecha_hora_inicio"))
        contexto["fecha_hora_fin_rpa"] = self.preparar_datos._normalizar_fecha(registro.get("fecha_hora_fin"))
        contexto["notificacion_baja"] = registro.get("notificacion_baja")
        contexto["fecha_hora_observacion_rpa"] = self.preparar_datos._normalizar_fecha(registro.get("fecha_hora_observacion_rpa"))
        contexto["detalle_creado"] = self.preparar_datos._normalizar_fecha(registro.get("detalle_creado"))
        contexto["fecha_hora_notificacion_baja_rpa"] = self.preparar_datos._normalizar_fecha(registro.get("fecha_hora_notificacion_baja_rpa"))

        # Campos no fecha
        contexto["plan_consumo_anterior_rpa"] = registro.get("plan_consumo_anterior_rpa")
        contexto["plan_consumo_asignado_rpa"] = registro.get("plan_consumo_asignado_rpa")
        contexto["estado_cuenta_anterior_rpa"] = registro.get("estado_cuenta_anterior_rpa")
        contexto["estado_cuenta_posterior_rpa"] = registro.get("estado_cuenta_posterior_rpa")
        contexto["forma_pago_anterior_rpa"] = registro.get("forma_pago_anterior_rpa")
        contexto["forma_pago_posterior_rpa"] = registro.get("forma_pago_posterior_rpa")
        contexto["situacion_cuenta_anterior_rpa"] = registro.get("situacion_cuenta_anterior_rpa")
        contexto["situacion_cuenta_posterior_rpa"] = registro.get("situacion_cuenta_posterior_rpa")
        contexto["servicios_asignados_rpa"] = registro.get("servicios_asignados_rpa")
        contexto["servicios_eliminados_rpa"] = registro.get("servicios_eliminados_rpa")
        contexto["facturas_pendientes_rpa"] = registro.get("facturas_pendientes_rpa")
        contexto["deuda_pendiente"] = registro.get("deuda_pendiente")
        contexto["billetera_prepago_rpa"] = registro.get("billetera_prepago_rpa")
        contexto["antiguedad_meses_rpa"] = registro.get("antiguedad_meses_rpa")
        contexto["codigo_plan_consumo_asignados_rpa"] = registro.get("codigo_plan_consumo_asignados_rpa")
        contexto["mensaje_observacion_rpa"] = registro.get("mensaje_observacion_rpa")

        # Campos de control interno
        contexto["fecha_exportacion"] = datetime.now().strftime("%Y-%m-%d")
        contexto["hora_exportacion"] = datetime.now().strftime("%H:%M:%S")

        # Incluir cualquier otro campo adicional de la vista
        for k, v in registro.items():
            if k not in contexto:
                contexto[k] = v

        return contexto, id_sharepoint, lista
