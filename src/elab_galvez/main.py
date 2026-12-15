import logging
import os

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from elab_galvez.domain.exceptions import (
    ArchivoInvalidoError,
    ElabGalvezError,
    InconsistenciaReciboError,
    ParseoReciboError,
)
from elab_galvez.infrastructure.web.routes import api_router, web_router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

IS_PROD = os.getenv("ENVIRONMENT", "development").lower() == "production"

app = FastAPI(
    title="eLab Gálvez",
    docs_url=None if IS_PROD else "/docs",
    redoc_url=None if IS_PROD else "/redoc",
    openapi_url=None if IS_PROD else "/openapi.json",
)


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


app.include_router(web_router)
app.include_router(api_router)