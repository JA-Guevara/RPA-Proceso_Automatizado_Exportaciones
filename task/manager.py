import logging
import time
import json
import os

from infrastructure.services.token_manager import TokenManager
from infrastructure.database.database import SessionLocal

from infrastructure.sharepoint_exporter.exportador_lista1 import ExportadorLista1
from infrastructure.sharepoint_exporter.exportador_lista2 import ExportadorLista2

from infrastructure.database.adapters.vista_sql_adapter import VistaSQLAdapter
from infrastructure.database.adapters.migracion_adapter import MigracionAdapter
from application.use_cases.preparar_contexto import PreparadorDeContextos

logger = logging.getLogger(__name__)


class TaskManagerExportador:

    def __init__(self, intervalo: int = 30):
        self.intervalo = intervalo
        self.mapeos = {
            "Lista_1": self._cargar_mapeo("lista1_mapeo.json"),
            "Lista_2": self._cargar_mapeo("lista2_mapeo.json"),
        }

    def _cargar_mapeo(self, filename: str) -> dict:
        carpeta = os.path.join(os.path.dirname(__file__), "..", "mapeos")
        ruta = os.path.abspath(os.path.join(carpeta, filename))

        if not os.path.exists(ruta):
            logger.error(f"❌ No se encontró el archivo de mapeo: {ruta}")
            return {}

        try:
            with open(ruta, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"❌ Error cargando mapeo {filename}: {e}")
            return {}

    def _refrescar_token(self, token_manager: TokenManager) -> str:
        try:
            return token_manager.get_token()
        except Exception as e:
            logger.error(f"❌ No se pudo refrescar token Graph API: {e}")
            return None

    def iniciar(self):

        logger.info("\n🚀 Iniciando ejecución del EXPORTADOR (modo continuo)...\n")

        token_manager = TokenManager()
        token = self._refrescar_token(token_manager)

        if not token:
            logger.error("❌ No se pudo obtener token inicial. Abortando...")
            return

        logger.info("🔐 Token inicial obtenido correctamente.")

        vista_adapter = VistaSQLAdapter()
        migracion_adapter = MigracionAdapter()
        preparador_contexto = PreparadorDeContextos()

        try:
            while True:

                # 🟦 Refrescar token antes de cada ciclo
                token = self._refrescar_token(token_manager)
                if not token:
                    logger.error("❌ Token inválido. Reintentando en 30s...")
                    time.sleep(30)
                    continue

                pendientes = vista_adapter.obtener_pendientes()

                if not pendientes:
                    logger.info(f"⏸️ No hay pendientes. Revisión en {self.intervalo}s...")
                    time.sleep(self.intervalo)
                    continue

                logger.info(f"📦 {len(pendientes)} pendientes detectados para exportación")

                for registro in pendientes:

                    # 🔍 Determinar lista destino
                    id_tipo_lista = registro.get("id_tipo_lista")
                    lista = "Lista_1" if id_tipo_lista == 1 else "Lista_2"

                    mapeo = self.mapeos.get(lista)
                    if not mapeo:
                        logger.warning(f"⚠️ No existe mapeo JSON definido para {lista}. Registro omitido.")
                        continue

                    # 🧱 Preparar contexto completo para exportar
                    contexto, id_sharepoint, _ = preparador_contexto.preparar(registro, lista)
                    if not id_sharepoint:
                        logger.warning(f"⚠️ Registro omitido: no contiene id_sharepoint válido.")
                        continue
                    # 🛠 Selección dinámica del exportador
                    exportador = (
                        ExportadorLista1(token, mapeo)
                        if lista == "Lista_1"
                        else ExportadorLista2(token, mapeo)
                    )
                    try:
                        # 🔧 Generar "fields" para Graph API
                        fields = exportador.construir_fields(contexto)

                        if not fields:
                            logger.warning(f"⚠️ No hay campos válidos para exportar en item={id_sharepoint}")
                            continue
                        exportador.actualizar_item(id_sharepoint, fields)
                        migracion_adapter.actualizar_estado_exportacion(
                            id_migracion=registro["id_migracion"],
                            exportado=True
                        )
                        logger.info(f"✅ Exportado correctamente → migración={registro['id_migracion']}")
                    except Exception as e:
                        logger.error(f"❌ Error exportando migración={registro['id_migracion']}: {e}")
                logger.info("✅ Lote exportado. Próxima revisión...\n")
                time.sleep(self.intervalo)
        except Exception as e:
            logger.exception(f"❌ Error fatal en TaskManagerExportador: {e}")
        finally:
            logger.info("🧹 Limpieza final completada.")
