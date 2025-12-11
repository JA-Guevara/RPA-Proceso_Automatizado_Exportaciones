import requests
import logging
import time
import random
from datetime import datetime

logger = logging.getLogger(__name__)

class ExportadorBase:

    MAX_RETRY = 6
    TIMEOUT = 60
    BACKOFF_BASE = 2

    def __init__(self, token, site_id, list_id, mapeo_campos):
        self.token = token
        self.site_id = site_id
        self.list_id = list_id
        self.mapeo = mapeo_campos

    def _headers(self):
        return {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/json",
            "Content-Type": "application/json"
        }

    @staticmethod
    def _serialize(val):
        if isinstance(val, datetime):
            return val.isoformat()
        return val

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

        for intento in range(1, self.MAX_RETRY + 1):
            try:
                response = requests.patch(
                    url,
                    headers=self._headers(),
                    json=fields,
                    timeout=self.TIMEOUT
                )
                
                if response.status_code in (200, 204):
                    logger.info(f"✅ Item {item_id} actualizado correctamente.")
                    return True

                if response.status_code == 429:
                    wait = int(response.headers.get("Retry-After", 5))
                    logger.warning(f"⏳ Throttling 429. Esperando {wait}s…")
                    time.sleep(wait)
                    continue

                response.raise_for_status()

            except Exception as e:
                logger.error(f"❌ Error actualizando item {item_id}: {e}")

            wait = min(self.BACKOFF_BASE ** intento + random.random(), 30)
            time.sleep(wait)

        raise Exception(f"❌ Fallo permanente al actualizar item {item_id}")

