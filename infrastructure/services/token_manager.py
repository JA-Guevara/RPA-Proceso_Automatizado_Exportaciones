import requests
import time
import logging
from config.config import EnvConfig

logger = logging.getLogger(__name__)

class TokenManager:
    def __init__(self):
        self.tenant_id = EnvConfig.EXP_TENANT_ID
        self.client_id = EnvConfig.EXP_CLIENT_ID
        self.client_secret = EnvConfig.EXP_CLIENT_SECRET
        self.scope = EnvConfig.EXP_GRAPH_SCOPE

        self.token = None
        self.expira_en = 0 

    def get_token(self) -> str:
        ahora = time.time()

        if self.token and ahora < self.expira_en:
            return self.token
        url = f"https://login.microsoftonline.com/{self.tenant_id}/oauth2/v2.0/token"
        data = {
            "grant_type": "client_credentials",
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "scope": self.scope
        }
        headers = {
            "Content-Type": "application/x-www-form-urlencoded"
        }
        try:
            response = requests.post(url, data=data, headers=headers, timeout=30)
            response.raise_for_status()

            body = response.json()
            access_token = body.get("access_token")
            expires_in = int(body.get("expires_in", 3600))  

            if not access_token:
                raise ValueError("Token Graph no encontrado en la respuesta.")

            self.token = access_token
            self.expira_en = ahora + expires_in - 60  

            logger.info("🔐 Token Graph obtenido correctamente (válido por 1 hora).")

            return self.token

        except Exception as e:
            logger.error(f"❌ Error al obtener token Graph: {e}")
            return None
