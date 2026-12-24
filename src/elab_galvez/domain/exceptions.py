class ElabGalvezError(Exception):
    """Excepción base del dominio."""


class ArchivoInvalidoError(ElabGalvezError):
    """Nombre, prefijo CA/DE o codificación inválida."""


class InconsistenciaReciboError(ElabGalvezError):
    """Los IDs de empleador o empleado no coinciden entre cabecera y detalle."""


class ParseoReciboError(ElabGalvezError):
    """El contenido del TXT no respeta el layout esperado."""


class CredencialesInvalidasError(ElabGalvezError):
    """Email inexistente o contraseña incorrecta."""


class UsuarioInactivoError(ElabGalvezError):
    """La cuenta fue deshabilitada por el administrador."""


class UsuarioYaExisteError(ElabGalvezError):
    """Ya existe un usuario registrado con ese email."""


class TokenInvalidoError(ElabGalvezError):
    """El token de sesión es inválido o expiró."""

class CambioPasswordRequeridoError(ElabGalvezError):
    """El usuario debe definir una contraseña propia antes de operar."""


class PasswordInvalidaError(ElabGalvezError):
    """La contraseña no cumple los requisitos mínimos o no coincide."""

class PermisoDenegadoError(ElabGalvezError):
    """El usuario autenticado no tiene permisos suficientes para esta acción."""