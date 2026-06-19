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