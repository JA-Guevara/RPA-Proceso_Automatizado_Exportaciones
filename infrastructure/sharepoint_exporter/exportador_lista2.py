import logging
from config.config import EnvConfig
from infrastructure.sharepoint_exporter.exportador_base import ExportadorBase

logger = logging.getLogger(__name__)


class ExportadorLista2(ExportadorBase):
    def __init__(self, token: str, mapeo_campos: dict):
        endpoint = EnvConfig.EXP_SP_LIST2_ENDPOINT + "/items"
        metadata_type = "SP.Data.Ejecucin_x0020_Pre_x0020_Pago_x0020_R_x0020_a_x0020_PrePagoListItem"
        super().__init__(token, endpoint, mapeo_campos, metadata_type)
