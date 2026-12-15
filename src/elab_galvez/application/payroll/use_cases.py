import logging
from io import BytesIO

from elab_galvez.domain.payroll.models import ReciboSueldo
from elab_galvez.domain.payroll.ports import PayrollParserPort, PdfGeneratorPort

logger = logging.getLogger(__name__)


class ParsearReciboUseCase:
    def __init__(self, parser: PayrollParserPort) -> None:
        self._parser = parser

    def ejecutar(
        self,
        nombre_cabecera: str,
        bytes_cabecera: bytes,
        nombre_detalle: str,
        bytes_detalle: bytes,
    ) -> ReciboSueldo:
        recibo = self._parser.parsear(
            nombre_cabecera=nombre_cabecera,
            bytes_cabecera=bytes_cabecera,
            nombre_detalle=nombre_detalle,
            bytes_detalle=bytes_detalle,
        )
        logger.info(
            "Recibo procesado: %s -> Neto: $%s",
            nombre_cabecera,
            recibo.sueldo_neto_bolsillo,
        )
        return recibo


class GenerarReciboPdfUseCase:
    def __init__(self, pdf_generator: PdfGeneratorPort) -> None:
        self._pdf_generator = pdf_generator

    def ejecutar(
        self,
        recibo: ReciboSueldo,
        logo_filename: str | None = None,
        firma_emp_filename: str | None = None,
        firma_trab_filename: str | None = None,
    ) -> BytesIO:
        return self._pdf_generator.generar(
            recibo=recibo,
            logo_filename=logo_filename,
            firma_emp_filename=firma_emp_filename,
            firma_trab_filename=firma_trab_filename,
        )