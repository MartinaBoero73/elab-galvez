import os
from functools import lru_cache
from pathlib import Path

from elab_galvez.application.payroll.use_cases import (
    GenerarReciboPdfUseCase,
    ParsearReciboUseCase,
)
from elab_galvez.infrastructure.adapters.pdf_generator.adapter import (
    ReportLabPdfGenerator,
)
from elab_galvez.infrastructure.adapters.storage.local_storage import LocalAssetStorage
from elab_galvez.infrastructure.adapters.txt_parser.adapter import LegacyTxtParser

WEB_DIR = Path(__file__).resolve().parent
BASE_DIR = WEB_DIR.parents[1]  # src/elab_galvez
ASSETS_DIR = Path(os.getenv("ASSETS_DIR", str(BASE_DIR / "assets")))


def get_parsear_recibo_use_case() -> ParsearReciboUseCase:
    return ParsearReciboUseCase(parser=LegacyTxtParser())


def get_generar_pdf_use_case() -> GenerarReciboPdfUseCase:
    return GenerarReciboPdfUseCase(pdf_generator=ReportLabPdfGenerator())


@lru_cache
def get_asset_storage() -> LocalAssetStorage:
    return LocalAssetStorage(base_dir=ASSETS_DIR)