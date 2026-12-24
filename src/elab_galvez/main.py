import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, RedirectResponse

from elab_galvez.domain.exceptions import (
    ArchivoInvalidoError,
    CambioPasswordRequeridoError,
    ElabGalvezError,
    InconsistenciaReciboError,
    ParseoReciboError,
    TokenInvalidoError,
    PermisoDenegadoError
)
from elab_galvez.infrastructure.adapters.persistence.database import init_db
from elab_galvez.infrastructure.web.auth_router import auth_router
from fastapi.staticfiles import StaticFiles
from elab_galvez.infrastructure.web.dependencies import IS_PROD, SESSION_COOKIE_NAME, WEB_DIR
from elab_galvez.infrastructure.web.routes import api_router, web_router
from elab_galvez.infrastructure.web.admin_router import admin_router

import mimetypes



logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield

mimetypes.add_type("text/css", ".css")
app = FastAPI(
    title="eLab Gálvez",
    lifespan=lifespan,
    docs_url=None if IS_PROD else "/docs",
    redoc_url=None if IS_PROD else "/redoc",
    openapi_url=None if IS_PROD else "/openapi.json",
)

app.mount("/static", StaticFiles(directory=str(WEB_DIR / "static")), name="static")

@app.exception_handler(TokenInvalidoError)
async def handle_auth_error(request: Request, exc: TokenInvalidoError):
    if request.url.path.startswith("/api"):
        return JSONResponse(
            status_code=401,
            content={"status": "error", "message": str(exc), "detail": str(exc)},
        )
    response = RedirectResponse(url="/login", status_code=303)
    response.delete_cookie(SESSION_COOKIE_NAME)
    return response

@app.exception_handler(CambioPasswordRequeridoError)
async def handle_password_change_required(
    request: Request,
    exc: CambioPasswordRequeridoError,
):
    if request.url.path.startswith("/api"):
        return JSONResponse(
            status_code=403,
            content={"status": "error", "message": str(exc), "detail": str(exc)},
        )
    return RedirectResponse(url="/account/password", status_code=303)

@app.exception_handler(PermisoDenegadoError)
async def handle_forbidden(request: Request, exc: PermisoDenegadoError):
    if request.url.path.startswith("/api"):
        return JSONResponse(
            status_code=403,
            content={"status": "error", "message": str(exc), "detail": str(exc)},
        )
    return RedirectResponse(url="/app", status_code=303)

@app.exception_handler(ArchivoInvalidoError)
@app.exception_handler(InconsistenciaReciboError)
async def handle_bad_request_error(request: Request, exc: ElabGalvezError):
    logger.warning("Domain validation error on %s: %s", request.url.path, exc)
    return JSONResponse(
        status_code=400,
        content={"status": "error", "message": str(exc), "detail": str(exc)},
    )


@app.exception_handler(ParseoReciboError)
async def handle_parse_error(request: Request, exc: ParseoReciboError):
    logger.error("Parse error on %s: %s", request.url.path, exc)
    return JSONResponse(
        status_code=422,
        content={"status": "error", "message": str(exc), "detail": str(exc)},
    )


@app.exception_handler(ElabGalvezError)
async def handle_generic_domain_error(request: Request, exc: ElabGalvezError):
    logger.error("Unhandled domain error on %s: %s", request.url.path, exc)
    return JSONResponse(
        status_code=400,
        content={"status": "error", "message": str(exc), "detail": str(exc)},
    )


app.include_router(auth_router)
app.include_router(web_router)
app.include_router(api_router)
app.include_router(admin_router)