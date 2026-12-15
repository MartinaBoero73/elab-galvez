import logging
import shutil
from pathlib import Path

from fastapi import APIRouter, Depends, File, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, Response, StreamingResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

from elab_galvez.application.payroll.use_cases import (
    GenerarReciboPdfUseCase,
    ParsearReciboUseCase,
)
from elab_galvez.domain.payroll.models import ReciboSueldo
from elab_galvez.infrastructure.web.dependencies import (
    get_generar_pdf_use_case,
    get_parsear_recibo_use_case,
)

logger = logging.getLogger(__name__)

WEB_DIR = Path(__file__).resolve().parent
BASE_DIR = WEB_DIR.parents[1]  # src/elab_galvez

templates = Jinja2Templates(directory=str(WEB_DIR / "templates"))
ASSETS_DIR = BASE_DIR / "assets"


def _guardar_temp(archivo: UploadFile | None, subcarpeta: str) -> str | None:
    """Saves an uploaded image safely into assets/<subcarpeta>."""
    if not archivo or not archivo.filename:
        return None
    filename = Path(archivo.filename).name
    destino_dir = ASSETS_DIR / subcarpeta
    destino_dir.mkdir(parents=True, exist_ok=True)
    with open(destino_dir / filename, "wb") as buffer:
        shutil.copyfileobj(archivo.file, buffer)
    return filename


def _listar_imagenes(subcarpeta: str) -> list[str]:
    ruta = ASSETS_DIR / subcarpeta
    if not ruta.exists():
        return []
    return [
        f.name
        for f in ruta.iterdir()
        if f.is_file() and f.suffix.lower() in {".png", ".jpg", ".jpeg"}
    ]


web_router = APIRouter(tags=["Web UI"])
api_router = APIRouter(prefix="/api/v1", tags=["REST API"])


# ==========================================
# WEB INTERFACE
# ==========================================
@web_router.get("/", response_class=HTMLResponse)
async def leer_interfaz(request: Request):
    return templates.TemplateResponse(request=request, name="index.html")


@web_router.post("/api/verificar")
async def verificar_modelo(
    txt_cabecera: UploadFile = File(...),
    txt_detalle: UploadFile = File(...),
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
    parsear_uc: ParsearReciboUseCase = Depends(get_parsear_recibo_use_case),
    generar_pdf_uc: GenerarReciboPdfUseCase = Depends(get_generar_pdf_use_case),
):
    recibo = parsear_uc.ejecutar(
        nombre_cabecera=txt_cabecera.filename or "",
        bytes_cabecera=await txt_cabecera.read(),
        nombre_detalle=txt_detalle.filename or "",
        bytes_detalle=await txt_detalle.read(),
    )
    pdf_buffer = generar_pdf_uc.ejecutar(
        recibo=recibo,
        logo_filename=_guardar_temp(logo, "logos"),
        firma_emp_filename=_guardar_temp(firma_emp, "firmas"),
        firma_trab_filename=_guardar_temp(firma_trab, "firmas"),
    )
    return Response(content=pdf_buffer.getvalue(), media_type="application/pdf")


# ==========================================
# REST API
# ==========================================
@api_router.get("/assets/logos")
def listar_logos():
    return {"logos": _listar_imagenes("logos")}


@api_router.get("/assets/firmas")
def listar_firmas():
    return {"firmas": _listar_imagenes("firmas")}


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
):
    buffer = generar_pdf_uc.ejecutar(
        recibo=payload.recibo,
        logo_filename=payload.logo_filename,
        firma_emp_filename=payload.firma_empleador_filename,
        firma_trab_filename=payload.firma_empleado_filename,
    )
    id_emp = payload.recibo.empleado.id_empleador
    id_leg = payload.recibo.empleado.id_empleado
    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=recibo_{id_emp}_{id_leg}.pdf"},
    )