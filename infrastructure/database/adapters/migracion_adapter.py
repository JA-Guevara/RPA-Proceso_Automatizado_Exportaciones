import logging
from infrastructure.database.database import SessionLocal
from infrastructure.database.repositories.migracion_repository import MigracionRepository

logger = logging.getLogger(__name__)

class MigracionAdapter:

    def __init__(self):
        self.repository = MigracionRepository()

    def actualizar_estado_exportacion(
        self, id_migracion: int, exportado: bool = True
    ) -> bool:
        """Marca ``estado_exportacion``. Devuelve ``True`` si actualizó una fila."""
        try:
            with SessionLocal() as db:
                actualizado = self.repository.actualizar_estado_exportacion(
                    db, id_migracion, exportado
                )

                if not actualizado:
                    db.rollback()
                    logger.warning(
                        f"⚠️ Migración id={id_migracion} no encontrada; "
                        "no se actualizó estado_exportacion."
                    )
                    return False

                db.commit()
                logger.info(
                    f"✅ estado_exportacion actualizado → id_migracion={id_migracion}, "
                    f"exportado={exportado}"
                )
                return True

        except Exception as e:
            logger.error(
                f"❌ Error al actualizar estado_exportacion para "
                f"id_migracion={id_migracion}: {e}",
                exc_info=True,
            )
            raise
