import json
import logging
import os
import time

import requests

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
    LIMITE_LOTE = 50
    COOLDOWN_PERMANENTE_SEGUNDOS = 1800  # 30 min para errores 4xx no recuperables
    COOLDOWN_TRANSITORIO_SEGUNDOS = 120  # 2 min si agota reintentos transitorios
    GRACIA_DETALLE_SEGUNDOS = 45         # espera breve si el Bot aún está escribiendo detalle

    def __init__(self, intervalo: int = 30):
        self.intervalo = intervalo
        self.mapeos = {
            "Lista_1": self._cargar_mapeo("lista1_mapeo.json"),
            "Lista_2": self._cargar_mapeo("lista2_mapeo.json"),
        }
        self._http_session = requests.Session()
        self._exportadores: dict[str, ExportadorLista1 | ExportadorLista2] = {}
        self._cooldowns: dict[int, float] = {}
        self._sin_detalle_visto: dict[int, float] = {}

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

    def _crear_exportador(self, lista: str, token: str, mapeo: dict, token_manager: TokenManager | None = None):
        exportador = self._exportadores.get(lista)
        if exportador is not None:
            exportador.actualizar_token(token)
            if token_manager is not None:
                exportador.token_manager = token_manager
            return exportador

        if lista == "Lista_1":
            exportador = ExportadorLista1(
                token, mapeo, token_manager=token_manager, session=self._http_session
            )
        elif lista == "Lista_2":
            exportador = ExportadorLista2(
                token, mapeo, token_manager=token_manager, session=self._http_session
            )
        else:
            return None

        self._exportadores[lista] = exportador
        return exportador

    def _limpiar_estados_temporales(self, ahora: float) -> None:
        expirados_cd = [mid for mid, hasta in self._cooldowns.items() if hasta <= ahora]
        for mid in expirados_cd:
            del self._cooldowns[mid]

        expirados_det = [
            mid for mid, visto_en in self._sin_detalle_visto.items()
            if (ahora - visto_en) > (self.GRACIA_DETALLE_SEGUNDOS * 10)
        ]
        for mid in expirados_det:
            del self._sin_detalle_visto[mid]

    def _marcar_exportados_seguro(self, migracion_adapter: MigracionAdapter, ids_exitosos: list[int]) -> None:
        if not ids_exitosos:
            return
        try:
            migracion_adapter.actualizar_estado_exportacion_lote(ids_exitosos, exportado=True)
            return
        except Exception:
            logger.warning("⚠️ Falló el marcado en lote; reintentando actualización individual 1×1...")

        for id_migracion in ids_exitosos:
            try:
                marcado = migracion_adapter.actualizar_estado_exportacion(
                    id_migracion=id_migracion,
                    exportado=True,
                )
                if not marcado:
                    logger.warning(
                        f"⚠️ No se marcó estado_exportacion (migración={id_migracion}). "
                        "Se reintentará en el próximo ciclo."
                    )
            except Exception as e:
                logger.error(
                    f"❌ Error marcando estado_exportacion migración={id_migracion}: {e}",
                    exc_info=True,
                )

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
                ahora = time.time()
                self._limpiar_estados_temporales(ahora)

                token = self._refrescar_token(token_manager)

                if not token:
                    logger.error("❌ Token inválido. Reintentando en 30s...")
                    time.sleep(30)
                    continue

                excluir_ids = list(self._cooldowns.keys())
                pendientes = vista_adapter.obtener_pendientes(
                    limite=self.LIMITE_LOTE,
                    excluir_ids=excluir_ids or None,
                )

                if not pendientes:
                    msg_cd = f" ({len(self._cooldowns)} en cooldown)" if self._cooldowns else ""
                    logger.info(f"⏸️ No hay pendientes{msg_cd}. Revisión en {self.intervalo}s...")
                    time.sleep(self.intervalo)
                    continue

                logger.info(f"📦 {len(pendientes)} pendientes detectados para exportación")

                por_lista: dict[str, list[tuple[int, int, dict]]] = {}
                exportadores_lote: dict[str, ExportadorLista1 | ExportadorLista2] = {}
                diferidos_detalle = 0

                for registro in pendientes:
                    id_migracion = registro.get("id_migracion")
                    id_tipo_lista = registro.get("id_tipo_lista")

                    # Resguardo ante race condition Bot (cambia id_estado antes de insertar migracion_detalle)
                    tiene_detalle = (
                        registro.get("id_detalle_migracion") is not None
                        or registro.get("id_detalle") is not None
                    )
                    if not tiene_detalle and id_migracion is not None:
                        primer_aviso = self._sin_detalle_visto.setdefault(id_migracion, ahora)
                        if (ahora - primer_aviso) < self.GRACIA_DETALLE_SEGUNDOS:
                            diferidos_detalle += 1
                            logger.info(
                                f"⏳ Esperando detalle RPA para migración={id_migracion} "
                                "(diferido al próximo ciclo)."
                            )
                            continue
                    if id_migracion is not None:
                        self._sin_detalle_visto.pop(id_migracion, None)

                    lista = self._resolver_lista(registro)
                    if not lista:
                        logger.warning(
                            f"⚠️ id_tipo_lista no soportado: {id_tipo_lista}. "
                            f"Registro omitido. id_migracion={id_migracion}"
                        )
                        if id_migracion is not None:
                            self._cooldowns[id_migracion] = ahora + self.COOLDOWN_PERMANENTE_SEGUNDOS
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
                        if id_migracion is not None:
                            self._cooldowns[id_migracion] = ahora + self.COOLDOWN_PERMANENTE_SEGUNDOS
                        continue

                    exportador = self._crear_exportador(lista, token, mapeo, token_manager=token_manager)
                    if not exportador:
                        logger.warning(
                            f"⚠️ No se pudo crear exportador para {lista}. "
                            f"id_migracion={id_migracion}"
                        )
                        continue

                    fields = exportador.construir_fields(contexto)
                    if not fields:
                        logger.warning(
                            f"⚠️ No hay campos válidos para exportar en "
                            f"item={id_sharepoint}, id_migracion={id_migracion}"
                        )
                        if id_migracion is not None:
                            self._cooldowns[id_migracion] = ahora + self.COOLDOWN_PERMANENTE_SEGUNDOS
                        continue

                    exportadores_lote[lista] = exportador
                    por_lista.setdefault(lista, []).append((id_migracion, id_sharepoint, fields))

                exitosos: list[int] = []
                for lista, items_lista in por_lista.items():
                    exportador = exportadores_lote[lista]
                    resultados_batch = exportador.actualizar_lote_batch(items_lista)
                    for mig_id, _sp_id, _fields in items_lista:
                        res = resultados_batch.get(mig_id, {})
                        if res.get("ok"):
                            exitosos.append(mig_id)
                        elif res.get("permanente"):
                            self._cooldowns[mig_id] = time.time() + self.COOLDOWN_PERMANENTE_SEGUNDOS
                        else:
                            self._cooldowns[mig_id] = time.time() + self.COOLDOWN_TRANSITORIO_SEGUNDOS

                self._marcar_exportados_seguro(migracion_adapter, exitosos)

                if len(pendientes) >= self.LIMITE_LOTE and diferidos_detalle < len(pendientes):
                    logger.info(
                        f"⚡ Lote procesado ({len(exitosos)}/{len(pendientes)} OK). "
                        "Continuando inmediatamente con el siguiente bloque..."
                    )
                    time.sleep(0.5)
                else:
                    logger.info(
                        f"✅ Lote procesado ({len(exitosos)}/{len(pendientes)} OK). "
                        f"Próxima revisión en {self.intervalo}s...\n"
                    )
                    time.sleep(self.intervalo)

        except Exception as e:
            logger.exception(f"❌ Error fatal en TaskManagerExportador: {e}")

        finally:
            try:
                self._http_session.close()
            except Exception:
                pass
            logger.info("🧹 Limpieza final completada.")