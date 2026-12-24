from fastapi import APIRouter, Depends, Form, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from elab_galvez.application.auth.use_cases import (
    CambiarPasswordUseCase,
    LoginUseCase,
    ResetearPasswordUseCase,
)
from elab_galvez.domain.auth.models import Usuario
from elab_galvez.domain.exceptions import (
    CredencialesInvalidasError,
    PasswordInvalidaError,
    TokenInvalidoError,
    UsuarioInactivoError,
)
from elab_galvez.infrastructure.web.dependencies import (
    IS_PROD,
    SESSION_COOKIE_NAME,
    get_cambiar_password_use_case,
    get_current_user,
    get_login_use_case,
    get_optional_user,
    get_resetear_password_use_case,
    templates,
)

auth_router = APIRouter(tags=["Auth"])


def _set_session_cookie(response: RedirectResponse, token: str) -> None:
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        secure=IS_PROD,
        samesite="lax",
        max_age=12 * 3600,
    )


@auth_router.get("/login", response_class=HTMLResponse)
async def login_page(
    request: Request,
    reset: str | None = Query(default=None),
    user: Usuario | None = Depends(get_optional_user),
):
    if user:
        destino = "/account/password" if user.must_change_password else "/app"
        return RedirectResponse(url=destino, status_code=303)

    notice = "Contraseña actualizada. Ya podés ingresar." if reset == "ok" else None
    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={"error": None, "notice": notice},
    )


@auth_router.post("/login", response_class=HTMLResponse)
async def login_submit(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    login_uc: LoginUseCase = Depends(get_login_use_case),
):
    try:
        usuario, token = login_uc.ejecutar(email=email, password=password)
    except (CredencialesInvalidasError, UsuarioInactivoError) as exc:
        return templates.TemplateResponse(
            request=request,
            name="login.html",
            context={"error": str(exc), "notice": None, "email": email},
            status_code=401,
        )

    destino = "/account/password" if usuario.must_change_password else "/app"
    response = RedirectResponse(url=destino, status_code=303)
    _set_session_cookie(response, token)
    return response


@auth_router.post("/logout")
async def logout():
    response = RedirectResponse(url="/", status_code=303)
    response.delete_cookie(key=SESSION_COOKIE_NAME)
    return response


@auth_router.get("/account/password", response_class=HTMLResponse)
async def change_password_page(
    request: Request,
    user: Usuario = Depends(get_current_user),
):
    return templates.TemplateResponse(
        request=request,
        name="change_password.html",
        context={"user": user, "error": None},
    )


@auth_router.post("/account/password", response_class=HTMLResponse)
async def change_password_submit(
    request: Request,
    new_password: str = Form(...),
    confirm_password: str = Form(...),
    current_password: str | None = Form(default=None),
    user: Usuario = Depends(get_current_user),
    cambiar_uc: CambiarPasswordUseCase = Depends(get_cambiar_password_use_case),
):
    try:
        nuevo_token = cambiar_uc.ejecutar(
            usuario=user,
            nueva_password=new_password,
            confirmacion=confirm_password,
            password_actual=current_password,
        )
    except (CredencialesInvalidasError, PasswordInvalidaError) as exc:
        return templates.TemplateResponse(
            request=request,
            name="change_password.html",
            context={"user": user, "error": str(exc)},
            status_code=400,
        )

    response = RedirectResponse(url="/app", status_code=303)
    _set_session_cookie(response, nuevo_token)
    return response


@auth_router.get("/reset-password", response_class=HTMLResponse)
async def reset_password_page(
    request: Request,
    token: str = Query(default=""),
    reset_uc: ResetearPasswordUseCase = Depends(get_resetear_password_use_case),
):
    try:
        usuario = reset_uc.validar_link(token)
        return templates.TemplateResponse(
            request=request,
            name="reset_password.html",
            context={
                "token": token,
                "email": usuario.email,
                "error": None,
                "invalid_link": False,
            },
        )
    except TokenInvalidoError as exc:
        return templates.TemplateResponse(
            request=request,
            name="reset_password.html",
            context={
                "token": "",
                "email": None,
                "error": str(exc),
                "invalid_link": True,
            },
            status_code=400,
        )


@auth_router.post("/reset-password", response_class=HTMLResponse)
async def reset_password_submit(
    request: Request,
    token: str = Form(...),
    new_password: str = Form(...),
    confirm_password: str = Form(...),
    reset_uc: ResetearPasswordUseCase = Depends(get_resetear_password_use_case),
):
    try:
        reset_uc.ejecutar(
            token=token,
            nueva_password=new_password,
            confirmacion=confirm_password,
        )
    except TokenInvalidoError as exc:
        return templates.TemplateResponse(
            request=request,
            name="reset_password.html",
            context={
                "token": "",
                "email": None,
                "error": str(exc),
                "invalid_link": True,
            },
            status_code=400,
        )
    except PasswordInvalidaError as exc:
        usuario = reset_uc.validar_link(token)
        return templates.TemplateResponse(
            request=request,
            name="reset_password.html",
            context={
                "token": token,
                "email": usuario.email,
                "error": str(exc),
                "invalid_link": False,
            },
            status_code=400,
        )

    response = RedirectResponse(url="/login?reset=ok", status_code=303)
    response.delete_cookie(key=SESSION_COOKIE_NAME)
    return response