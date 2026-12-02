import logging
from config.config import EnvConfig
from infrastructure.sharepoint_exporter.exportador_base import ExportadorBase

logger = logging.getLogger(__name__)

class ExportadorLista1(ExportadorBase):

    def __init__(self, token, mapeo_campos, token_manager=None, session=None):
        super().__init__(
            token,
            EnvConfig.EXP_SITE_ID,
            EnvConfig.EXP_LIST1_ID,
            mapeo_campos,
            token_manager=token_manager,
            session=session,
        )
