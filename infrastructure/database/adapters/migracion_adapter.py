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

    def actualizar_estado_exportacion_lote(
        self, ids_migracion: list[int], exportado: bool = True
    ) -> int:
        """Marca ``estado_exportacion`` en bloque en una sola transacción."""
        if not ids_migracion:
            return 0
        try:
            with SessionLocal() as db:
                actualizados = self.repository.actualizar_estado_exportacion_lote(
                    db, ids_migracion, exportado
                )
                db.commit()
                logger.info(
                    f"✅ estado_exportacion actualizado en lote → "
                    f"{actualizados}/{len(ids_migracion)} filas (exportado={exportado})"
                )
                return actualizados
        except Exception as e:
            logger.error(
                f"❌ Error actualizando estado_exportacion en lote ({len(ids_migracion)} IDs): {e}",
                exc_info=True,
            )
            raise
