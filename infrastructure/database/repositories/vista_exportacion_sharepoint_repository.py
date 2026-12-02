import logging

from sqlalchemy import select

from infrastructure.database.models.vista_exportacion_sharepoint_model import (
    VistaExportacionSharepointModel,
)

logger = logging.getLogger(__name__)


class VistaExportacionSharepointRepository:
    """Lectura **read-only** de ``dbo.vistaExportacionSharepoint`` vía ORM.

    Solo ejecuta ``select()``: no inserta, actualiza ni borra. La vista ya aplica
    el filtro de pendientes (``id_estado <> 1`` y ``estado_exportacion = 0``), así
    que el bot no agrega lógica de filtrado: simplemente consume lo que la vista
    expone. Recibe la sesión (``db``) por parámetro y no hace commit.

    El marcado de "exportado" NO se hace aquí: va en ``MigracionRepository``,
    contra la tabla real ``migracion`` (ver ``actualizar_estado_exportacion``).
    """

    def hay_pendientes_exportacion(self, db) -> bool:
        """Indica si la vista expone al menos una fila pendiente."""
        stmt = select(VistaExportacionSharepointModel.id_migracion).limit(1)
        return db.execute(stmt).first() is not None

    def obtener_pendientes_exportacion(
        self,
        db,
        limit: int = 50,
        excluir_ids: list[int] | set[int] | None = None,
    ) -> list[dict]:
        """Devuelve hasta ``limit`` filas pendientes como lista de ``dict``."""
        stmt = select(VistaExportacionSharepointModel)
        if excluir_ids:
            excluidos = list(dict.fromkeys(excluir_ids))[:1500]
            for i in range(0, len(excluidos), 1000):
                bloque = excluidos[i:i + 1000]
                stmt = stmt.where(~VistaExportacionSharepointModel.id_migracion.in_(bloque))
        stmt = (
            stmt
            .order_by(VistaExportacionSharepointModel.id_migracion.asc())
            .limit(limit)
        )
        filas = db.execute(stmt).scalars().all()
        return [fila.to_dict() for fila in filas]

    def obtener_por_id_migracion(self, db, id_migracion: int) -> dict | None:
        """Devuelve una fila de la vista por ``id_migracion`` o ``None``."""
        stmt = select(VistaExportacionSharepointModel).where(
            VistaExportacionSharepointModel.id_migracion == id_migracion
        )
        fila = db.execute(stmt).scalars().first()
        return fila.to_dict() if fila else None
