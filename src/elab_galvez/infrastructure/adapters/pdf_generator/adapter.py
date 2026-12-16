from io import BytesIO

from elab_galvez.domain.payroll.models import ReciboSueldo
from elab_galvez.domain.payroll.ports import AssetsRecibo
from elab_galvez.infrastructure.adapters.pdf_generator.pdf_builder import generar_pdf


class ReportLabPdfGenerator:
    def generar(
        self,
        recibo: ReciboSueldo,
        assets: AssetsRecibo | None = None,
    ) -> BytesIO:
        return generar_pdf(recibo=recibo, assets=assets)