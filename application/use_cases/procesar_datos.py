from datetime import datetime, timedelta, timezone


class PreparadorDatos:
    @staticmethod
    def _normalizar_fecha(valor):
        if not valor:
            return None

        if isinstance(valor, datetime):
            if valor.tzinfo is not None:
                valor_utc = valor.astimezone(timezone.utc)
            else:
                # Timestamps locales naive en Bolivia (UTC-4) -> UTC
                valor_utc = valor + timedelta(hours=4)
            return valor_utc.strftime("%Y-%m-%dT%H:%M:%SZ")

        if isinstance(valor, str):
            texto = valor.strip()
            if not texto:
                return None

            # Intento ISO-8601 (con o sin Z / offset)
            try:
                iso = texto[:-1] + "+00:00" if texto.endswith("Z") else texto
                dt = datetime.fromisoformat(iso)
                return PreparadorDatos._normalizar_fecha(dt)
            except ValueError:
                pass

            formatos = [
                "%Y-%m-%d %H:%M:%S.%f",
                "%Y-%m-%d %H:%M:%S",
                "%d/%m/%Y %H:%M:%S",
                "%d/%m/%Y %H:%M",
                "%Y-%m-%dT%H:%M:%S",
                "%Y-%m-%d",
            ]
            for fmt in formatos:
                try:
                    dt = datetime.strptime(texto, fmt)
                    dt_utc = dt + timedelta(hours=4)
                    return dt_utc.strftime("%Y-%m-%dT%H:%M:%SZ")
                except ValueError:
                    continue

        return None
