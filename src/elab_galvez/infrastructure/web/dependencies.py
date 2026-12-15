from elab_galvez.application.payroll.use_cases import (
    GenerarReciboPdfUseCase,
    ParsearReciboUseCase,
)
from elab_galvez.infrastructure.adapters.pdf_generator.adapter import (
    ReportLabPdfGenerator,
)
from elab_galvez.infrastructure.adapters.txt_parser.adapter import LegacyTxtParser


def get_parsear_recibo_use_case() -> ParsearReciboUseCase:
    return ParsearReciboUseCase(parser=LegacyTxtParser())


def get_generar_pdf_use_case() -> GenerarReciboPdfUseCase:
    return GenerarReciboPdfUseCase(pdf_generator=ReportLabPdfGenerator())