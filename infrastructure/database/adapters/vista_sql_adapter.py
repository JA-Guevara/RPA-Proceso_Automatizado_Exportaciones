import logging
from infrastructure.database.database import SessionLocal
from infrastructure.database.repositories.vista_exportacion_sharepoint_repository import (
    VistaExportacionSharepointRepository,
)

logger = logging.getLogger(__name__)

class VistaSQLAdapter:
    def __init__(self):
        self.repository = VistaExportacionSharepointRepository()
        logger.info("⚙️ VistaSQLAdapter inicializado (vista dbo.vistaExportacionSharepoint, ORM).")

    def obtener_pendientes(
        self,
        limite: int = 50,
        excluir_ids: list[int] | set[int] | None = None,
    ) -> list[dict]:
        try:
            with SessionLocal() as db:
                return self.repository.obtener_pendientes_exportacion(
                    db, limite, excluir_ids=excluir_ids
                )
        except Exception as e:
            logger.error(f"❌ Error consultando la vista de exportación: {e}", exc_info=True)
            return []

    def hay_pendientes(self) -> bool:
        try:
            with SessionLocal() as db:
                return self.repository.hay_pendientes_exportacion(db)
        except Exception as e:
            logger.error(f"❌ Error validando pendientes de exportación: {e}", exc_info=True)
            return False

    def obtener_por_id_migracion(self, id_migracion: int) -> dict | None:
        try:
            with SessionLocal() as db:
                return self.repository.obtener_por_id_migracion(db, id_migracion)
        except Exception as e:
            logger.error(
                f"❌ Error obteniendo migración {id_migracion} de la vista: {e}", exc_info=True
            )
            return None
