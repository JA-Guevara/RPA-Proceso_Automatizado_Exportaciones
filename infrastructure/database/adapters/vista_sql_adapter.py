from sqlalchemy import text
from infrastructure.database.database import SessionLocal
from config.config import EnvConfig
import logging

logger = logging.getLogger(__name__)

class VistaSQLAdapter:
    def __init__(self):
        self.vista = EnvConfig.EXP_BOT_VISTA
        logger.info(f"⚙️ VistaSQLAdapter inicializado → Vista: {self.vista}")

    def obtener_pendientes(self, limite: int = 1000) -> list[dict]:
        """Obtiene los registros que la vista expone como pendientes de exportar (sin filtrar por id_estado)."""
        try:
            with SessionLocal() as db:
                sql = text(f"""
                    SELECT TOP {limite} *
                    FROM {self.vista} WITH (NOLOCK)
                    ORDER BY id_migracion ASC
                """)
                result = db.execute(sql)
                rows = result.mappings().all()

                logger.info(f"📦 Registros obtenidos desde {self.vista}: {len(rows)} filas.")
                return [dict(r) for r in rows]

        except Exception as e:
            logger.error(f"❌ Error consultando la vista {self.vista}: {e}", exc_info=True)
            return []

    def hay_pendientes_para_exportar(self) -> bool:
        """Verifica si la vista tiene al menos un registro disponible para exportar."""
        try:
            with SessionLocal() as db:
                sql = text(f"""
                    SELECT TOP 1 1
                    FROM {self.vista} WITH (NOLOCK)
                """)
                result = db.execute(sql)
                hay = result.scalar() is not None

                logger.info(f"🔍 Pendientes disponibles en {self.vista}: {'Sí' if hay else 'No'}.")
                return hay

        except Exception as e:
            logger.error(f"❌ Error validando pendientes en {self.vista}: {e}", exc_info=True)
            return False
