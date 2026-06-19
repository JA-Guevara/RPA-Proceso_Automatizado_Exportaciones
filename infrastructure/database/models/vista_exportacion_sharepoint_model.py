from sqlalchemy import Boolean, Column, DateTime, Integer, String
from infrastructure.database.database import Base

class VistaExportacionSharepointModel(Base):

    __tablename__ = "vistaExportacionSharepoint"
    __table_args__ = {"schema": "dbo"}

    # === Cabecera de migración (INNER JOINs → no nulos) ===
    id_migracion = Column(Integer, primary_key=True)        # m.id
    id_detalle_migracion = Column(Integer, nullable=True)   # md.id (LEFT JOIN → puede ser NULL)
    numero_linea = Column(String(50), nullable=False)       # l.nro_linea
    id_sharepoint = Column(Integer, nullable=False)         # m.id_sharepoint
    id_tipo_lista = Column(Integer, nullable=False)         # m.id_tipo_lista
    nombre_lista = Column(String(100), nullable=False)      # tl.nombre
    id_tipo_baja = Column(Integer, nullable=False)          # m.id_tipo_baja
    nombre_tipo_baja = Column(String(100), nullable=False)  # tb.nombre
    id_estado = Column(Integer, nullable=False)             # m.id_estado
    nombre_estado = Column(String(100), nullable=False)     # e.nombre
    estado_exportacion = Column(Boolean, nullable=True)     # m.estado_exportacion
    lote = Column(String(100), nullable=False)              # m.lote

    # === Detalle de migración (LEFT JOIN → todo nullable) ===
    fecha_hora_inicio = Column(DateTime, nullable=True)
    fecha_hora_fin = Column(DateTime, nullable=True)
    plan_consumo_anterior_rpa = Column(String(200), nullable=True)
    plan_consumo_asignado_rpa = Column(String(200), nullable=True)
    estado_cuenta_anterior_rpa = Column(String(10), nullable=True)
    estado_cuenta_posterior_rpa = Column(String(10), nullable=True)
    forma_pago_anterior_rpa = Column(String(30), nullable=True)
    forma_pago_posterior_rpa = Column(String(30), nullable=True)
    situacion_cuenta_anterior_rpa = Column(String(30), nullable=True)
    situacion_cuenta_posterior_rpa = Column(String(30), nullable=True)
    servicios_asignados_rpa = Column(String(50), nullable=True)
    servicios_eliminados_rpa = Column(String(50), nullable=True)
    facturas_pendientes_rpa = Column(Integer, nullable=True)
    deuda_pendiente = Column(String(50), nullable=True)
    billetera_prepago_rpa = Column(String(1000), nullable=True)
    antiguedad_meses_rpa = Column(Integer, nullable=True)
    codigo_plan_consumo_asignados_rpa = Column(Integer, nullable=True)
    notificacion_baja = Column(String(10), nullable=True)
    fecha_hora_observacion_rpa = Column(DateTime, nullable=True)
    fecha_hora_notificacion_baja_rpa = Column(DateTime, nullable=True)
    mensaje_observacion_rpa = Column(String(1000), nullable=True)
    detalle_creado = Column(DateTime, nullable=True)        # md.creado

    def to_dict(self) -> dict:
        """Devuelve la fila como ``dict`` con las mismas claves que las columnas de la vista."""
        return {col.key: getattr(self, col.key) for col in self.__table__.columns}
