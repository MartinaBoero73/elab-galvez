from dataclasses import dataclass
from io import BytesIO
from typing import Protocol

from elab_galvez.domain.payroll.models import ReciboSueldo


@dataclass(frozen=True)
class AssetsRecibo:
    logo: bytes | None = None
    firma_empleador: bytes | None = None
    firma_trabajador: bytes | None = None


class AssetStoragePort(Protocol):
    def listar(self, categoria: str) -> list[str]: ...
    def obtener_bytes(self, categoria: str, filename: str | None) -> bytes | None: ...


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
        assets: AssetsRecibo | None = None,
    ) -> BytesIO: ...