import os
from uuid import UUID

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from elab_galvez.application.auth.use_cases import (
    CambiarEstadoUsuarioUseCase,
    GenerarTokenReseteoUseCase,
    InvitarUsuarioUseCase,
    ListarUsuariosUseCase,
)
from elab_galvez.domain.auth.models import RolUsuario, Usuario
from elab_galvez.domain.exceptions import ElabGalvezError
from elab_galvez.infrastructure.web.dependencies import (
    get_admin_user,
    get_cambiar_estado_usuario_use_case,
    get_generar_token_reseteo_use_case,
    get_invitar_usuario_use_case,
    get_listar_usuarios_use_case,
    templates,
)

admin_router = APIRouter(prefix="/admin", tags=["Admin"])


def _get_base_url(request: Request) -> str:
    env_url = os.getenv("APP_BASE_URL", "").strip()
    if env_url:
        return env_url.rstrip("/")
    return str(request.base_url).rstrip("/")


def _render_admin_panel(
    request: Request,
    admin: Usuario,
    listar_uc: ListarUsuariosUseCase,
    *,
    error: str | None = None,
    notice: str | None = None,
    generated_link: str | None = None,
    generated_for: str | None = None,
    generated_label: str | None = None,
    status_code: int = 200,
) -> HTMLResponse:
    response = templates.TemplateResponse(
        request=request,
        name="admin_users.html",
        context={
            "user": admin,
            "users": listar_uc.ejecutar(),
            "error": error,
            "notice": notice,
            "generated_link": generated_link,
            "generated_for": generated_for,
            "generated_label": generated_label,
        },
        status_code=status_code,
    )
    response.headers["Cache-Control"] = "no-store"
    return response


@admin_router.get("/usuarios", response_class=HTMLResponse)
async def admin_users_page(
    request: Request,
    admin: Usuario = Depends(get_admin_user),
    listar_uc: ListarUsuariosUseCase = Depends(get_listar_usuarios_use_case),
):
    return _render_admin_panel(request, admin, listar_uc)


@admin_router.post("/usuarios", response_class=HTMLResponse)
async def admin_create_user(
    request: Request,
    email: str = Form(...),
    nombre: str = Form(...),
    rol: str = Form(default="operador"),
    admin: Usuario = Depends(get_admin_user),
    invitar_uc: InvitarUsuarioUseCase = Depends(get_invitar_usuario_use_case),
    listar_uc: ListarUsuariosUseCase = Depends(get_listar_usuarios_use_case),
):
    try:
        rol_enum = RolUsuario(rol)
        creado, token = invitar_uc.ejecutar(
            email=email,
            nombre=nombre,
            rol=rol_enum,
            minutos_expiracion=1440,
        )
    except (ElabGalvezError, ValueError) as exc:
        return _render_admin_panel(
            request,
            admin,
            listar_uc,
            error=str(exc),
            status_code=400,
        )

    link = f"{_get_base_url(request)}/reset-password?token={token}"
    return _render_admin_panel(
        request,
        admin,
        listar_uc,
        notice=f"Cuenta creada para {creado.nombre} ({creado.email}).",
        generated_link=link,
        generated_for=creado.email,
        generated_label="Enlace de activación (válido 24 hs · un solo uso)",
    )


@admin_router.post("/usuarios/{user_id}/reset-link", response_class=HTMLResponse)
async def admin_generate_reset_link(
    request: Request,
    user_id: UUID,
    admin: Usuario = Depends(get_admin_user),
    listar_uc: ListarUsuariosUseCase = Depends(get_listar_usuarios_use_case),
    reset_link_uc: GenerarTokenReseteoUseCase = Depends(get_generar_token_reseteo_use_case),
):
    usuarios = listar_uc.ejecutar()
    objetivo = next((u for u in usuarios if u.id == user_id), None)
    if not objetivo:
        return _render_admin_panel(
            request, admin, listar_uc, error="Usuario no encontrado.", status_code=404
        )

    try:
        usuario, token = reset_link_uc.ejecutar(email=objetivo.email, minutos_expiracion=60)
    except ElabGalvezError as exc:
        return _render_admin_panel(
            request, admin, listar_uc, error=str(exc), status_code=400
        )

    link = f"{_get_base_url(request)}/reset-password?token={token}"
    return _render_admin_panel(
        request,
        admin,
        listar_uc,
        generated_link=link,
        generated_for=usuario.email,
        generated_label="Enlace de recuperación (válido 60 min · un solo uso)",
    )


@admin_router.post("/usuarios/{user_id}/toggle-active", response_class=HTMLResponse)
async def admin_toggle_active(
    request: Request,
    user_id: UUID,
    admin: Usuario = Depends(get_admin_user),
    toggle_uc: CambiarEstadoUsuarioUseCase = Depends(get_cambiar_estado_usuario_use_case),
    listar_uc: ListarUsuariosUseCase = Depends(get_listar_usuarios_use_case),
):
    try:
        toggle_uc.ejecutar(target_user_id=user_id, admin_user_id=admin.id)
    except ElabGalvezError as exc:
        return _render_admin_panel(
            request, admin, listar_uc, error=str(exc), status_code=400
        )

    return RedirectResponse(url="/admin/usuarios", status_code=303)