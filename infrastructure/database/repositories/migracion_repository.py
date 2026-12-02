from sqlalchemy import func, update

from infrastructure.database.models.migracion_model import MigracionModel


class MigracionRepository:

    def obtener_por_id(self, db, id_migracion: int) -> MigracionModel | None:
        return db.get(MigracionModel, id_migracion)

    def actualizar_estado_exportacion(
        self,
        db,
        id_migracion: int,
        exportado: bool = True,
    ) -> bool:
        migracion = self.obtener_por_id(db, id_migracion)

        if migracion is None:
            return False

        migracion.estado_exportacion = exportado

        return True

    def actualizar_estado_exportacion_lote(
        self,
        db,
        ids_migracion: list[int],
        exportado: bool = True,
        chunk_size: int = 1000,
    ) -> int:
        """Actualiza ``estado_exportacion`` en bloque (1 UPDATE por cada 1000 IDs)."""
        if not ids_migracion:
            return 0
        unicos = list(dict.fromkeys(ids_migracion))
        actualizados = 0
        for i in range(0, len(unicos), chunk_size):
            bloque = unicos[i:i + chunk_size]
            stmt = (
                update(MigracionModel)
                .where(MigracionModel.id.in_(bloque))
                .values(estado_exportacion=exportado, modificado=func.now())
            )
            res = db.execute(stmt)
            actualizados += int(res.rowcount or 0)
        return actualizados