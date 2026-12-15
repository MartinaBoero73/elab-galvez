import logging

from elab_galvez.domain.exceptions import (
    ArchivoInvalidoError,
    InconsistenciaReciboError,
    ParseoReciboError,
)
from elab_galvez.domain.payroll.models import ReciboSueldo
from elab_galvez.infrastructure.adapters.txt_parser.legacy_parser import (
    parsear_recibo_completo,
)
from elab_galvez.infrastructure.adapters.txt_parser.regex_rules import (
    ARCHIVO_METADATA_PATTERN,
)

logger = logging.getLogger(__name__)


class LegacyTxtParser:
    def _extraer_metadata(self, nombre_archivo: str, prefijo_esperado: str) -> tuple[str, str]:
        if not nombre_archivo.upper().startswith(prefijo_esperado):
            raise ArchivoInvalidoError(
                f"Se esperaba un archivo que comience con '{prefijo_esperado}' "
                f"(recibido: '{nombre_archivo}')."
            )
        match = ARCHIVO_METADATA_PATTERN.search(nombre_archivo)
        if not match:
            raise ArchivoInvalidoError(
                f"El archivo '{nombre_archivo}' no respeta el formato {prefijo_esperado}xxxYYY.txt."
            )
        return match.group(1), match.group(2)

    def parsear(
        self,
        nombre_cabecera: str,
        bytes_cabecera: bytes,
        nombre_detalle: str,
        bytes_detalle: bytes,
    ) -> ReciboSueldo:
        emp_cab, leg_cab = self._extraer_metadata(nombre_cabecera, "CA")
        emp_det, leg_det = self._extraer_metadata(nombre_detalle, "DE")

        if emp_cab != emp_det or leg_cab != leg_det:
            raise InconsistenciaReciboError(
                f"Inconsistencia entre archivos: Cabecera corresponde a Emp {emp_cab}-Leg {leg_cab}, "
                f"pero Detalle corresponde a Emp {emp_det}-Leg {leg_det}."
            )

        try:
            texto_cabecera = bytes_cabecera.decode("utf-8", errors="replace")
            texto_detalle = bytes_detalle.decode("utf-8", errors="replace")
        except Exception as e:
            logger.error("Error decodificando bytes: %s", e)
            raise ArchivoInvalidoError("Los archivos no contienen texto válido.") from e

        try:
            return parsear_recibo_completo(
                texto_cabecera=texto_cabecera,
                texto_detalle=texto_detalle,
                id_empleador=emp_cab,
                id_empleado=leg_cab,
            )
        except Exception as e:
            logger.exception("Fallo interno al parsear el recibo.")
            raise ParseoReciboError(f"El contenido no coincide con el layout esperado: {e}") from e