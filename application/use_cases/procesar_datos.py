from datetime import datetime, timedelta

class PreparadorDatos:
    @staticmethod
    def _normalizar_fecha(valor):

        if not valor:
            return None

        # Si ya es datetime
        if isinstance(valor, datetime):
            # Ajustar +4h para compensar la diferencia
            valor_utc = valor + timedelta(hours=4)
            return valor_utc.strftime("%Y-%m-%dT%H:%M:%SZ")

        # Si es string, intentar parseo
        if isinstance(valor, str):
            formatos = [
                "%Y-%m-%d %H:%M:%S.%f",
                "%Y-%m-%d %H:%M:%S",
                "%d/%m/%Y %H:%M",
                "%Y-%m-%dT%H:%M:%S",
                "%Y-%m-%d"
            ]
            for fmt in formatos:
                try:
                    dt = datetime.strptime(valor.strip(), fmt)
                    dt_utc = dt + timedelta(hours=4)
                    return dt_utc.strftime("%Y-%m-%dT%H:%M:%SZ")
                except ValueError:
                    continue

        return None
