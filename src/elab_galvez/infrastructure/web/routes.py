from pathlib import Path

from fastapi import APIRouter, Depends, File, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, Response, StreamingResponse
from pydantic import BaseModel

from elab_galvez.application.payroll.use_cases import (
    GenerarReciboPdfUseCase,
    ParsearReciboUseCase,
)
from elab_galvez.domain.auth.models import Usuario
from elab_galvez.domain.exceptions import ArchivoInvalidoError
from elab_galvez.domain.payroll.models import ReciboSueldo
from elab_galvez.domain.payroll.ports import AssetsRecibo, AssetStoragePort
from elab_galvez.infrastructure.web.dependencies import (
    get_asset_storage,
    get_generar_pdf_use_case,
    get_optional_user,
    get_parsear_recibo_use_case,
    get_verified_user,
    templates,
)

MAX_IMAGE_BYTES = 3 * 1024 * 1024  # 3 MB
ALLOWED_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg"}


async def _leer_imagen_opcional(archivo: UploadFile | None) -> bytes | None:
    if not archivo or not archivo.filename:
        return None
    ext = Path(archivo.filename).suffix.lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise ArchivoInvalidoError(
            f"Formato de imagen no soportado ('{ext}'). Usá PNG o JPG."
        )
    data = await archivo.read()
    if not data:
        return None
    if len(data) > MAX_IMAGE_BYTES:
        raise ArchivoInvalidoError("La imagen supera el tamaño máximo permitido (3 MB).")
    return data


web_router = APIRouter(tags=["Web UI"])
api_router = APIRouter(
    prefix="/api/v1",
    tags=["REST API"],
    dependencies=[Depends(get_verified_user)],
)


# ==========================================
# WEB INTERFACE (PUBLIC + PROTECTED)
# ==========================================
@web_router.get("/", response_class=HTMLResponse)
async def landing(
    request: Request,
    user: Usuario | None = Depends(get_optional_user),
):
    return templates.TemplateResponse(
        request=request,
        name="landing.html",
        context={"user": user},
    )


@web_router.get("/app", response_class=HTMLResponse)
async def leer_interfaz(
    request: Request,
    user: Usuario = Depends(get_verified_user),
):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"user": user},
    )


@web_router.post("/api/verificar")
async def verificar_modelo(
    txt_cabecera: UploadFile = File(...),
    txt_detalle: UploadFile = File(...),
    _user: Usuario = Depends(get_verified_user),
    parsear_uc: ParsearReciboUseCase = Depends(get_parsear_recibo_use_case),
):
    recibo = parsear_uc.ejecutar(
        nombre_cabecera=txt_cabecera.filename or "",
        bytes_cabecera=await txt_cabecera.read(),
        nombre_detalle=txt_detalle.filename or "",
        bytes_detalle=await txt_detalle.read(),
    )
    return JSONResponse(
        content={
            "status": "ok",
            "empleado": recibo.empleado.nombre,
            "empleador": recibo.empleador.nombre,
            "sueldo_neto": float(recibo.sueldo_neto_bolsillo),
            "costo_total": float(recibo.costo_total_empleador),
            "periodo": recibo.periodo.formato_estandar,
        }
    )


@web_router.post("/api/generar")
async def generar_recibo_pdf(
    txt_cabecera: UploadFile = File(...),
    txt_detalle: UploadFile = File(...),
    logo: UploadFile | None = File(None),
    firma_emp: UploadFile | None = File(None),
    firma_trab: UploadFile | None = File(None),
    _user: Usuario = Depends(get_verified_user),
    parsear_uc: ParsearReciboUseCase = Depends(get_parsear_recibo_use_case),
    generar_pdf_uc: GenerarReciboPdfUseCase = Depends(get_generar_pdf_use_case),
):
    recibo = parsear_uc.ejecutar(
        nombre_cabecera=txt_cabecera.filename or "",
        bytes_cabecera=await txt_cabecera.read(),
        nombre_detalle=txt_detalle.filename or "",
        bytes_detalle=await txt_detalle.read(),
    )
    assets = AssetsRecibo(
        logo=await _leer_imagen_opcional(logo),
        firma_empleador=await _leer_imagen_opcional(firma_emp),
        firma_trabajador=await _leer_imagen_opcional(firma_trab),
    )
    pdf_buffer = generar_pdf_uc.ejecutar(recibo=recibo, assets=assets)
    return Response(content=pdf_buffer.getvalue(), media_type="application/pdf")


# ==========================================
# REST API (PROTECTED BY api_router)
# ==========================================
@api_router.get("/assets/logos")
def listar_logos(storage: AssetStoragePort = Depends(get_asset_storage)):
    return {"logos": storage.listar("logos")}


@api_router.get("/assets/firmas")
def listar_firmas(storage: AssetStoragePort = Depends(get_asset_storage)):
    return {"firmas": storage.listar("firmas")}


@api_router.post("/recibos/parsear", response_model=ReciboSueldo)
async def parsear_archivos_txt(
    archivo_cabecera: UploadFile = File(...),
    archivo_detalle: UploadFile = File(...),
    parsear_uc: ParsearReciboUseCase = Depends(get_parsear_recibo_use_case),
):
    return parsear_uc.ejecutar(
        nombre_cabecera=archivo_cabecera.filename or "",
        bytes_cabecera=await archivo_cabecera.read(),
        nombre_detalle=archivo_detalle.filename or "",
        bytes_detalle=await archivo_detalle.read(),
    )


class GenerarPdfRequest(BaseModel):
    recibo: ReciboSueldo
    logo_filename: str | None = None
    firma_empleador_filename: str | None = None
    firma_empleado_filename: str | None = None


@api_router.post("/recibos/generar-pdf")
async def generar_pdf_endpoint(
    payload: GenerarPdfRequest,
    generar_pdf_uc: GenerarReciboPdfUseCase = Depends(get_generar_pdf_use_case),
    storage: AssetStoragePort = Depends(get_asset_storage),
):
    assets = AssetsRecibo(
        logo=storage.obtener_bytes("logos", payload.logo_filename),
        firma_empleador=storage.obtener_bytes("firmas", payload.firma_empleador_filename),
        firma_trabajador=storage.obtener_bytes("firmas", payload.firma_empleado_filename),
    )
    buffer = generar_pdf_uc.ejecutar(recibo=payload.recibo, assets=assets)
    id_emp = payload.recibo.empleado.id_empleador
    id_leg = payload.recibo.empleado.id_empleado
    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=recibo_{id_emp}_{id_leg}.pdf"},
    )