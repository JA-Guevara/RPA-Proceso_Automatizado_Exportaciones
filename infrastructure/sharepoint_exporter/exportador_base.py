from datetime import datetime
import logging
import random
import time

import requests

logger = logging.getLogger(__name__)


class SharePointPermanentError(Exception):
    """Error HTTP no transitorio (400/403/404/422) al actualizar SharePoint."""

    def __init__(self, status_code: int, item_id: int, detail: str):
        super().__init__(f"HTTP {status_code} en item {item_id}: {detail}")
        self.status_code = status_code
        self.item_id = item_id
        self.detail = detail


class ExportadorBase:

    MAX_RETRY = 6
    TIMEOUT = 60
    BACKOFF_BASE = 2
    MAX_BATCH_SIZE = 20
    NON_RETRYABLE_STATUSES = {400, 403, 404, 422}

    def __init__(self, token, site_id, list_id, mapeo_campos, token_manager=None, session=None):
        self.token = token
        self.site_id = site_id
        self.list_id = list_id
        self.mapeo = mapeo_campos
        self.token_manager = token_manager
        self._session = session or requests.Session()

    def actualizar_token(self, token: str) -> None:
        self.token = token

    def _reiniciar_session(self) -> None:
        try:
            self._session.close()
        except Exception:
            pass
        self._session = requests.Session()

    def _refrescar_token(self) -> bool:
        if not self.token_manager:
            return False
        if hasattr(self.token_manager, "invalidar"):
            self.token_manager.invalidar()
        nuevo = self.token_manager.get_token()
        if not nuevo:
            return False
        self.token = nuevo
        return True

    def _headers(self):
        return {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

    @staticmethod
    def _serialize(val):
        if isinstance(val, datetime):
            return val.isoformat()
        return val

    @staticmethod
    def _extraer_detalle_error(body) -> str:
        if isinstance(body, dict):
            err = body.get("error")
            if isinstance(err, dict):
                code = err.get("code", "")
                msg = err.get("message", "")
                return f"{code}: {msg}"[:400] if code else str(msg)[:400]
            return str(body)[:400]
        return str(body or "")[:400]

    def construir_fields(self, contexto: dict) -> dict:
        fields = {}

        for campo_sp, campo_ctx in self.mapeo.items():
            if campo_ctx is None:
                continue

            valor = contexto.get(campo_ctx)

            if valor is None or str(valor).strip() in ("", "None", "nan"):
                continue

            fields[campo_sp] = self._serialize(valor)

        return fields

    def actualizar_item(self, item_id: int, fields: dict):
        url = (
            f"https://graph.microsoft.com/v1.0/sites/{self.site_id}"
            f"/lists/{self.list_id}/items/{item_id}/fields"
        )
        token_refrescado = False

        for intento in range(1, self.MAX_RETRY + 1):
            try:
                response = self._session.patch(
                    url,
                    headers=self._headers(),
                    json=fields,
                    timeout=self.TIMEOUT,
                )

                if response.status_code in (200, 204):
                    logger.info(f"✅ Item {item_id} actualizado correctamente.")
                    return True

                if response.status_code == 401:
                    if not token_refrescado and self._refrescar_token():
                        token_refrescado = True
                        logger.warning(f"🔐 Token expirado (401) actualizando item {item_id}; renovado, reintentando...")
                        continue
                    logger.error(f"❌ Error de autorización (401) actualizando item {item_id}.")
                    raise SharePointPermanentError(401, item_id, "Unauthorized")

                if response.status_code == 429:
                    wait = int(response.headers.get("Retry-After", 5))
                    logger.warning(f"⏳ Throttling 429 en item {item_id}. Esperando {wait}s…")
                    time.sleep(wait)
                    continue

                if response.status_code in self.NON_RETRYABLE_STATUSES:
                    try:
                        detalle = self._extraer_detalle_error(response.json())
                    except Exception:
                        detalle = (response.text or "")[:400]
                    logger.error(
                        f"❌ Error permanente actualizando item {item_id} "
                        f"(HTTP {response.status_code}): {detalle}"
                    )
                    raise SharePointPermanentError(response.status_code, item_id, detalle)

                response.raise_for_status()

            except SharePointPermanentError:
                raise

            except (
                requests.exceptions.SSLError,
                requests.exceptions.ChunkedEncodingError,
                requests.exceptions.ConnectionError,
            ) as e:
                logger.warning(f"🌐 Error de conexión en item {item_id} (intento {intento}): {e}")
                self._reiniciar_session()

            except Exception as e:
                logger.error(f"❌ Error actualizando item {item_id} (intento {intento}): {e}")

            wait = min(self.BACKOFF_BASE ** intento + random.random(), 30)
            time.sleep(wait)

        raise Exception(f"❌ Fallo permanente tras reintentos al actualizar item {item_id}")

    def actualizar_lote_batch(self, items: list[tuple[int, int, dict]]) -> dict[int, dict]:
        """Actualiza múltiples ítems usando Microsoft Graph ``$batch`` (hasta 20 por POST).

        Args:
            items: lista de tuplas ``(id_migracion, id_sharepoint, fields)``.

        Returns:
            dict ``{id_migracion: {"ok": bool, "permanente": bool, "error": str | None}}``.
        """
        resultados: dict[int, dict] = {}
        if not items:
            return resultados

        for offset in range(0, len(items), self.MAX_BATCH_SIZE):
            bloque = items[offset:offset + self.MAX_BATCH_SIZE]
            self._procesar_bloque_batch(bloque, resultados)

        return resultados

    def _procesar_bloque_batch(
        self,
        bloque: list[tuple[int, int, dict]],
        resultados: dict[int, dict],
    ) -> None:
        pendientes = list(bloque)
        token_refrescado = False

        for intento in range(1, self.MAX_RETRY + 1):
            if not pendientes:
                return

            mapa_req = {str(idx): entry for idx, entry in enumerate(pendientes, start=1)}
            payload = {
                "requests": [
                    {
                        "id": req_id,
                        "method": "PATCH",
                        "url": f"/sites/{self.site_id}/lists/{self.list_id}/items/{sp_id}/fields",
                        "headers": {"Content-Type": "application/json"},
                        "body": fields,
                    }
                    for req_id, (_mig_id, sp_id, fields) in mapa_req.items()
                ]
            }

            try:
                response = self._session.post(
                    "https://graph.microsoft.com/v1.0/$batch",
                    headers=self._headers(),
                    json=payload,
                    timeout=self.TIMEOUT,
                )
            except (
                requests.exceptions.SSLError,
                requests.exceptions.ChunkedEncodingError,
                requests.exceptions.ConnectionError,
            ) as e:
                logger.warning(f"🌐 Error de conexión en $batch (intento {intento}): {e}")
                self._reiniciar_session()
                time.sleep(min(self.BACKOFF_BASE ** intento + random.random(), 30))
                continue
            except Exception as e:
                logger.warning(f"⚠️ Error ejecutando $batch (intento {intento}): {e}")
                time.sleep(min(self.BACKOFF_BASE ** intento + random.random(), 30))
                continue

            if response.status_code == 401 and not token_refrescado and self._refrescar_token():
                token_refrescado = True
                logger.warning("🔐 Token expirado en $batch (401); renovado, reintentando...")
                continue

            if response.status_code == 429:
                wait = int(response.headers.get("Retry-After", 5))
                logger.warning(f"⏳ Throttling 429 en $batch. Esperando {wait}s…")
                time.sleep(wait)
                continue

            if response.status_code in self.NON_RETRYABLE_STATUSES:
                logger.warning(
                    f"⚠️ Endpoint $batch rechazado (HTTP {response.status_code}); "
                    "usando PATCH individual como fallback."
                )
                self._fallback_individual(pendientes, resultados)
                return

            if not response.ok:
                logger.warning(f"⚠️ Error HTTP {response.status_code} en $batch (intento {intento}).")
                time.sleep(min(self.BACKOFF_BASE ** intento + random.random(), 30))
                continue

            try:
                respuestas = response.json().get("responses", [])
            except Exception as e:
                logger.warning(f"⚠️ JSON inválido en respuesta $batch: {e}")
                self._fallback_individual(pendientes, resultados)
                return

            reintentables: list[tuple[int, int, dict]] = []
            max_retry_after = 0
            necesita_refresh = False
            respondidos = set()

            for sub in respuestas:
                req_id = str(sub.get("id"))
                entry = mapa_req.get(req_id)
                if entry is None:
                    continue
                respondidos.add(req_id)
                mig_id, sp_id, _fields = entry
                status = int(sub.get("status", 500))

                if status in (200, 204):
                    logger.info(f"✅ Item {sp_id} actualizado correctamente ($batch).")
                    resultados[mig_id] = {"ok": True, "permanente": False, "error": None}
                    continue

                if status == 401:
                    necesita_refresh = True
                    reintentables.append(entry)
                    continue

                if status in self.NON_RETRYABLE_STATUSES:
                    detalle = self._extraer_detalle_error(sub.get("body"))
                    logger.error(
                        f"❌ Error permanente en $batch item={sp_id} migración={mig_id} "
                        f"(HTTP {status}): {detalle}"
                    )
                    resultados[mig_id] = {
                        "ok": False,
                        "permanente": True,
                        "error": f"HTTP {status}: {detalle}",
                    }
                    continue

                if status == 429:
                    sub_headers = {k.lower(): v for k, v in (sub.get("headers") or {}).items()}
                    try:
                        max_retry_after = max(max_retry_after, int(sub_headers.get("retry-after", 5)))
                    except ValueError:
                        max_retry_after = max(max_retry_after, 5)
                else:
                    detalle = self._extraer_detalle_error(sub.get("body"))
                    logger.warning(
                        f"⚠️ Sub-petición $batch fallida item={sp_id} (HTTP {status}): {detalle}"
                    )
                reintentables.append(entry)

            for req_id, entry in mapa_req.items():
                if req_id not in respondidos:
                    reintentables.append(entry)

            pendientes = reintentables
            if not pendientes:
                return

            if necesita_refresh and not token_refrescado and self._refrescar_token():
                token_refrescado = True
                continue

            wait = max(max_retry_after, min(self.BACKOFF_BASE ** intento + random.random(), 30))
            logger.info(f"🔄 Reintentando {len(pendientes)} ítems en $batch tras {wait:.1f}s...")
            time.sleep(wait)

        for mig_id, sp_id, _fields in pendientes:
            logger.error(f"❌ Agotados reintentos en $batch para item={sp_id} migración={mig_id}")
            resultados[mig_id] = {
                "ok": False,
                "permanente": False,
                "error": "Agotados reintentos en $batch",
            }

    def _fallback_individual(
        self,
        pendientes: list[tuple[int, int, dict]],
        resultados: dict[int, dict],
    ) -> None:
        for mig_id, sp_id, fields in pendientes:
            try:
                self.actualizar_item(sp_id, fields)
                resultados[mig_id] = {"ok": True, "permanente": False, "error": None}
            except SharePointPermanentError as e:
                resultados[mig_id] = {"ok": False, "permanente": True, "error": str(e)}
            except Exception as e:
                resultados[mig_id] = {"ok": False, "permanente": False, "error": str(e)}

