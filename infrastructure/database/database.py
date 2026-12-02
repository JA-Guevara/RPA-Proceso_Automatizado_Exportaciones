import logging

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from config.config import EnvConfig

logger = logging.getLogger(__name__)

Base = declarative_base()


def _resolver_database_url() -> str:
    """Devuelve la URL de conexión validando que exista (fail-fast).

    Evita armar un engine con ``None`` y reventar más tarde con un error críptico.
    Se espera una cadena completa, p. ej.:
        mssql+pyodbc://usuario:clave@servidor/base?driver=ODBC+Driver+17+for+SQL+Server
    """
    if not EnvConfig.EXP_DATABASE_URL:
        raise RuntimeError(
            "EXP_DATABASE_URL no está configurado. "
            "Define EXP_DATABASE_URL en el archivo .env."
        )

    return EnvConfig.EXP_DATABASE_URL


DATABASE_URL = _resolver_database_url()

# pool_pre_ping: valida la conexión antes de usarla (evita errores por conexiones
#   muertas tras la inactividad entre ciclos del worker).
# pool_recycle: recicla conexiones cada 30 min para no chocar con timeouts del
#   servidor/firewall en un proceso de larga duración.
engine_kwargs = {
    "pool_pre_ping": True,
    "pool_recycle": 1800,
}
if DATABASE_URL.lower().startswith("mssql"):
    engine_kwargs["fast_executemany"] = True

engine = create_engine(
    DATABASE_URL,
    **engine_kwargs,
)

SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
)

logger.info("🗄️ Engine SQLAlchemy del Exportador inicializado.")
