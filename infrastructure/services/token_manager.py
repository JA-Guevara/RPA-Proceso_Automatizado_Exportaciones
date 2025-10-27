import requests
import logging
import time
from config.config import EnvConfig

logger = logging.getLogger(__name__)

class TokenManager:
    def __init__(self):
        self.tenant_id = EnvConfig.EXP_SP_TENANT_ID
        self.client_id = f"{EnvConfig.EXP_SP_CLIENT_ID}@{self.tenant_id}"
        self.client_secret = EnvConfig.EXP_SP_CLIENT_SECRET
        self.resource = EnvConfig.EXP_SP_RESOURCE
        self.token = None
        self.expiry_time = 0  # timestamp en segundos

    def get_token(self) -> str:
        now = time.time()
        # Si ya tengo token válido, lo devuelvo
        if self.token and now < self.expiry_time:
            return self.token

        url = f"https://accounts.accesscontrol.windows.net/{self.tenant_id}/tokens/OAuth/2"

        data = {
            "grant_type": "client_credentials",
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "resource": self.resource
        }
        headers = {"Content-Type": "application/x-www-form-urlencoded"}

        try:
            response = requests.post(url, data=data, headers=headers)
            response.raise_for_status()
            result = response.json()

            self.token = result.get("access_token")
            expires_in = int(result.get("expires_in", 3600))  # segundos
            self.expiry_time = now + expires_in - 60  # margen de 1 min

            if not self.token:
                raise ValueError("Token no encontrado en la respuesta")

            logger.info(f"🔐 Token obtenido, expira en {expires_in} segundos.")
            return self.token

        except Exception as e:
            logger.error(f"❌ Error al obtener el token de acceso: {e}")
            return None
