import logging
import time
from infrastructure.services.token_manager import TokenManager
from infrastructure.database.database import SessionLocal
from infrastructure.sharepoint_exporter.exportador_lista1 import ExportadorLista1
from infrastructure.sharepoint_exporter.exportador_lista2 import ExportadorLista2
from infrastructure.database.adapters.vista_sql_adapter import VistaSQLAdapter
from infrastructure.database.adapters.migracion_adapter import MigracionAdapter  # ✅ nuevo import
from application.use_cases.preparar_contexto import PreparadorDeContextos
import json
import os

logger = logging.getLogger(__name__)

class TaskManagerExportador:
    def __init__(self, intervalo: int = 30):
        self.intervalo = intervalo
        self.mapeos = {
            "Lista_1": self._cargar_mapeo("lista1_mapeo.json"),
            "Lista_2": self._cargar_mapeo("lista2_mapeo.json"),
        }

    def _cargar_mapeo(self, filename: str) -> dict:
        ruta = os.path.join(os.path.dirname(__file__), "..", "mapeos", filename)
        if not os.path.exists(ruta):
            logger.error(f"❌ No se encontró el mapeo {filename}")
            return {}
        with open(ruta, "r", encoding="utf-8") as f:
            return json.load(f)

    def iniciar(self):
        logger.info("\n🚀 Iniciando ejecución del EXPORTADOR (modo continuo)...\n")
        token = TokenManager().get_token()
        if not token:
            logger.error("❌ No se pudo obtener token.")
            return
        logger.info("🔐 Token obtenido correctamente.")

        db_session = SessionLocal()
        adapter = VistaSQLAdapter()
        preparador = PreparadorDeContextos()
        migracion_adapter = MigracionAdapter()  # ✅ inicializamos el adapter de detalle

        try:
            while True:
                pendientes = adapter.obtener_pendientes()
                if not pendientes:
                    logger.info(f"⏸️ No hay pendientes. Esperando {self.intervalo}s...")
                    time.sleep(self.intervalo)
                    continue  # vuelve a chequear

                logger.info(f"📦 Encontrados {len(pendientes)} pendientes para exportar")

                for tarea in pendientes:
                    lista = "Lista_1" if tarea.get("id_tipo_lista") == 1 else "Lista_2"
                    mapeo_campos = self.mapeos.get(lista, {})
                    if not mapeo_campos:
                        logger.warning(f"⚠️ Sin mapeo definido para {lista}, se omite.")
                        continue

                    contexto, id_elem, _ = preparador.preparar(tarea, lista)
                    if not id_elem:
                        logger.warning("⚠️ Registro sin id_sharepoint, se omite.")
                        continue

                    if lista == "Lista_1":
                        exportador = ExportadorLista1(token, mapeo_campos)
                    else:
                        exportador = ExportadorLista2(token, mapeo_campos)

                    try:
                        exportador.actualizar_item(contexto, id_elem)
                        migracion_adapter.actualizar_estado_exportacion(
                            id_migracion=tarea["id_migracion"],
                            exportado=True
                        )
                        logger.info(f"📤 Exportado y marcado: id_migracion={tarea['id_migracion']}")
                    except Exception as e:
                        logger.error(f"❌ Error exportando id_migracion={tarea['id_migracion']}: {e}")

                logger.info("✅ Lote de pendientes procesado. Volviendo a consultar...\n")
                time.sleep(self.intervalo)

        except Exception as e:
            logger.exception(f"❌ Error general en TaskManagerExportador: {e}")
        finally:
            db_session.close()
            logger.info("🧹 Sesión cerrada.")
