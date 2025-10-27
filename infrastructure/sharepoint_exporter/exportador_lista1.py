import logging
from config.config import EnvConfig
from infrastructure.sharepoint_exporter.exportador_base import ExportadorBase

logger = logging.getLogger(__name__)

class ExportadorLista1(ExportadorBase):
    def __init__(self, token: str, mapeo_campos: dict):
        endpoint = EnvConfig.EXP_SP_LIST1_ENDPOINT + "/items"
        metadata_type = "SP.Data.GestionbajamovilhogarListItem"
        super().__init__(token, endpoint, mapeo_campos, metadata_type)
