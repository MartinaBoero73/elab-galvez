import logging
from pathlib import Path

logger = logging.getLogger(__name__)


class LocalAssetStorage:
    EXTENSIONES_VALIDAS = {".png", ".jpg", ".jpeg"}

    def __init__(self, base_dir: Path) -> None:
        self._base_dir = base_dir.resolve()
        (self._base_dir / "logos").mkdir(parents=True, exist_ok=True)
        (self._base_dir / "firmas").mkdir(parents=True, exist_ok=True)

    def listar(self, categoria: str) -> list[str]:
        carpeta = self._base_dir / categoria
        if not carpeta.exists():
            return []
        return sorted(
            f.name
            for f in carpeta.iterdir()
            if f.is_file() and f.suffix.lower() in self.EXTENSIONES_VALIDAS
        )

    def obtener_bytes(self, categoria: str, filename: str | None) -> bytes | None:
        if not filename:
            return None
        ruta = self._base_dir / categoria / Path(filename).name
        if not ruta.is_file():
            logger.warning("Asset no encontrado en disco: %s", ruta)
            return None
        return ruta.read_bytes()