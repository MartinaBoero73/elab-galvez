class ElabGalvezError(Exception):
    """Excepción base del dominio."""


class ArchivoInvalidoError(ElabGalvezError):
    """Nombre, prefijo CA/DE o codificación inválida."""


class InconsistenciaReciboError(ElabGalvezError):
    """Los IDs de empleador o empleado no coinciden entre cabecera y detalle."""


class ParseoReciboError(ElabGalvezError):
    """El contenido del TXT no respeta el layout esperado."""