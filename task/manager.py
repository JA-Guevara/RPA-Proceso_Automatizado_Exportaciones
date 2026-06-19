import json
import logging
import os
import time

from application.use_cases.preparar_contexto import PreparadorDeContextos
from infrastructure.database.adapters.migracion_adapter import MigracionAdapter
from infrastructure.database.adapters.vista_sql_adapter import VistaSQLAdapter
from infrastructure.services.token_manager import TokenManager
from infrastructure.sharepoint_exporter.exportador_lista1 import ExportadorLista1
from infrastructure.sharepoint_exporter.exportador_lista2 import ExportadorLista2

logger = logging.getLogger(__name__)


class TaskManagerExportador:

    LISTAS_POR_ID = {
        1: "Lista_1",
        2: "Lista_2",
    }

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
            logger.error(f"❌ Error cargando mapeo {filename}: {e}", exc_info=True)
            return {}

    def _refrescar_token(self, token_manager: TokenManager) -> str | None:
        try:
            return token_manager.get_token()
        except Exception as e:
            logger.error(f"❌ No se pudo refrescar token Graph API: {e}", exc_info=True)
            return None

    def _resolver_lista(self, registro: dict) -> str | None:
        id_tipo_lista = registro.get("id_tipo_lista")
        return self.LISTAS_POR_ID.get(id_tipo_lista)

    def _crear_exportador(self, lista: str, token: str, mapeo: dict):
        if lista == "Lista_1":
            return ExportadorLista1(token, mapeo)

        if lista == "Lista_2":
            return ExportadorLista2(token, mapeo)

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
                    id_migracion = registro.get("id_migracion")
                    id_tipo_lista = registro.get("id_tipo_lista")

                    lista = self._resolver_lista(registro)

                    if not lista:
                        logger.warning(
                            f"⚠️ id_tipo_lista no soportado: {id_tipo_lista}. "
                            f"Registro omitido. id_migracion={id_migracion}"
                        )
                        continue

                    mapeo = self.mapeos.get(lista)

                    if not mapeo:
                        logger.warning(
                            f"⚠️ No existe mapeo JSON definido para {lista}. "
                            f"Registro omitido. id_migracion={id_migracion}"
                        )
                        continue

                    contexto, id_sharepoint, _ = preparador_contexto.preparar(
                        registro,
                        lista,
                    )

                    if not id_sharepoint:
                        logger.warning(
                            f"⚠️ Registro omitido: no contiene id_sharepoint válido. "
                            f"id_migracion={id_migracion}"
                        )
                        continue

                    exportador = self._crear_exportador(lista, token, mapeo)

                    if not exportador:
                        logger.warning(
                            f"⚠️ No se pudo crear exportador para {lista}. "
                            f"id_migracion={id_migracion}"
                        )
                        continue

                    try:
                        fields = exportador.construir_fields(contexto)

                        if not fields:
                            logger.warning(
                                f"⚠️ No hay campos válidos para exportar en "
                                f"item={id_sharepoint}, id_migracion={id_migracion}"
                            )
                            continue

                        exportador.actualizar_item(id_sharepoint, fields)

                        marcado = migracion_adapter.actualizar_estado_exportacion(
                            id_migracion=id_migracion,
                            exportado=True,
                        )

                        if marcado:
                            logger.info(
                                f"✅ Exportado correctamente → "
                                f"migración={id_migracion}, item={id_sharepoint}, lista={lista}"
                            )
                        else:
                            logger.warning(
                                f"⚠️ Item {id_sharepoint} actualizado en SharePoint, "
                                f"pero no se marcó estado_exportacion "
                                f"(migración={id_migracion}). "
                                "Se reintentará en el próximo ciclo."
                            )

                    except Exception as e:
                        logger.error(
                            f"❌ Error exportando migración={id_migracion}, "
                            f"item={id_sharepoint}, lista={lista}: {e}",
                            exc_info=True,
                        )

                logger.info("✅ Lote exportado. Próxima revisión...\n")
                time.sleep(self.intervalo)

        except Exception as e:
            logger.exception(f"❌ Error fatal en TaskManagerExportador: {e}")

        finally:
            logger.info("🧹 Limpieza final completada.")