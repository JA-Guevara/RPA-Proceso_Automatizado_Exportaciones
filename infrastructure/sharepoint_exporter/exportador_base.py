import requests
import logging
import json
from datetime import datetime

logger = logging.getLogger(__name__)

class ExportadorBase:

    def __init__(self, token: str, endpoint: str, mapeo_campos: dict, metadata_type: str):
        self.token = token
        self.endpoint = endpoint.rstrip("/")
        self.mapeo_campos = mapeo_campos
        self.metadata_type = metadata_type
        self.headers = {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/json;odata=verbose",
            "Content-Type": "application/json;odata=verbose",
            "X-HTTP-Method": "MERGE",
            "IF-MATCH": "*"
        }

    @staticmethod
    def _json_serializer(obj):
        """Serializador JSON compatible con SharePoint."""
        if isinstance(obj, datetime):
            return obj.strftime("%Y-%m-%dT%H:%M:%SZ")
        return str(obj)

    def construir_payload(self, contexto: dict) -> dict:
        fields = {}

        for col_sp, clave_ctx in self.mapeo_campos.items():
            if not clave_ctx:
                continue

            valor = contexto.get(clave_ctx)

            # 🔹 No enviar valores nulos, vacíos o "NaN"
            if (
                valor is None
                or str(valor).strip().lower() in ("none", "nan", "")
            ):
                continue
            # 🔹 Mantener valores válidos (no reconvertir fechas)
            fields[col_sp] = valor
        # Solo incluir campos válidos
        payload = {
            "__metadata": {"type": self.metadata_type},
            **fields
        }
        logger.debug(
            f"🧱 Payload construido (campos válidos {len(fields)}):\n"
            f"{json.dumps(payload, indent=2, default=self._json_serializer)}"
        )
        return payload


    def actualizar_item(self, contexto: dict, id_elem: int):
        """
        Actualiza un ítem existente en SharePoint mediante método MERGE.
        """
        if not id_elem:
            raise ValueError("❌ No se proporcionó un id_elem válido para actualizar el ítem.")

        url = f"{self.endpoint}({id_elem})"
        payload = self.construir_payload(contexto)

        logger.info(f"📤 Actualizando ítem ID={id_elem}")
        logger.debug(f"Payload preparado:\n{json.dumps(payload, indent=2, default=self._json_serializer)}")

        response = requests.post(
            url,
            headers=self.headers,
            data=json.dumps(payload, default=self._json_serializer)
        )

        if not response.ok:
            logger.error(f"❌ Error {response.status_code}: {response.text}")
            raise Exception(
                f"Falló actualización de ítem {id_elem}: {response.status_code} - {response.text}"
            )

        logger.info(f"✅ Ítem {id_elem} actualizado correctamente.")
        return response.json() if response.text else {"status": "ok"}
