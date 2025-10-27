from sqlalchemy import text
from config.config import EnvConfig
from infrastructure.database.database import SessionLocal

class MigracionAdapter:
    def __init__(self):
        self.tabla = EnvConfig.BOT_TABLA_MIGRACION 

    def actualizar_estado_exportacion(self, id_migracion: int, exportado: bool = True):
        try:
            with SessionLocal() as db:
                sql = text(f"""
                    UPDATE {self.tabla}
                    SET estado_exportacion = :estado
                    WHERE id = :id_migracion
                """)
                db.execute(sql, {
                    "estado": 1 if exportado else 0,
                    "id_migracion": id_migracion
                })
                db.commit()
                print(f"✅ Estado de exportación actualizado → id_detalle={id_migracion}, exportado={exportado}")
        except Exception as e:
            print(f"❌ Error al actualizar estado_exportacion para id_detalle={id_migracion}: {e}")
