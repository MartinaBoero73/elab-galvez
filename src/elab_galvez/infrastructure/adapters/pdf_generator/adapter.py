from io import BytesIO

from elab_galvez.domain.payroll.models import ReciboSueldo
from elab_galvez.infrastructure.adapters.pdf_generator.pdf_builder import generar_pdf


class ReportLabPdfGenerator:
    def generar(
        self,
        recibo: ReciboSueldo,
        logo_filename: str | None = None,
        firma_emp_filename: str | None = None,
        firma_trab_filename: str | None = None,
    ) -> BytesIO:
        return generar_pdf(
            recibo=recibo,
            logo_filename=logo_filename,
            firma_emp_filename=firma_emp_filename,
            firma_trab_filename=firma_trab_filename,
        )