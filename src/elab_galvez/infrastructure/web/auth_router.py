from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from elab_galvez.application.auth.use_cases import LoginUseCase
from elab_galvez.domain.auth.models import Usuario
from elab_galvez.domain.exceptions import (
    CredencialesInvalidasError,
    UsuarioInactivoError,
)
from elab_galvez.infrastructure.web.dependencies import (
    IS_PROD,
    SESSION_COOKIE_NAME,
    get_login_use_case,
    get_optional_user,
    templates,
)

auth_router = APIRouter(tags=["Auth"])


@auth_router.get("/login", response_class=HTMLResponse)
async def login_page(
    request: Request,
    user: Usuario | None = Depends(get_optional_user),
):
    if user:
        return RedirectResponse(url="/app", status_code=303)
    return templates.TemplateResponse(request=request, name="login.html", context={"error": None})


@auth_router.post("/login", response_class=HTMLResponse)
async def login_submit(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    login_uc: LoginUseCase = Depends(get_login_use_case),
):
    try:
        _usuario, token = login_uc.ejecutar(email=email, password=password)
    except (CredencialesInvalidasError, UsuarioInactivoError) as exc:
        return templates.TemplateResponse(
            request=request,
            name="login.html",
            context={"error": str(exc), "email": email},
            status_code=401,
        )

    response = RedirectResponse(url="/app", status_code=303)
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        secure=IS_PROD,
        samesite="lax",
        max_age=12 * 3600,
    )
    return response


@auth_router.post("/logout")
async def logout():
    response = RedirectResponse(url="/", status_code=303)
    response.delete_cookie(key=SESSION_COOKIE_NAME)
    return response