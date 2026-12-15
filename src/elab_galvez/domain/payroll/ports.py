from io import BytesIO
from typing import Protocol

from elab_galvez.domain.payroll.models import ReciboSueldo


class PayrollParserPort(Protocol):
    def parsear(
        self,
        nombre_cabecera: str,
        bytes_cabecera: bytes,
        nombre_detalle: str,
        bytes_detalle: bytes,
    ) -> ReciboSueldo: ...


class PdfGeneratorPort(Protocol):
    def generar(
        self,
        recibo: ReciboSueldo,
        logo_filename: str | None = None,
        firma_emp_filename: str | None = None,
        firma_trab_filename: str | None = None,
    ) -> BytesIO: ...