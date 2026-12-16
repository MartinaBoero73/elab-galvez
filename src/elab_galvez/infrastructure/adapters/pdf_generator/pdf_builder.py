from io import BytesIO
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate

from elab_galvez.domain.payroll.models import ReciboSueldo
from elab_galvez.domain.payroll.ports import AssetsRecibo
from elab_galvez.infrastructure.adapters.pdf_generator.pdf_utils import construir_estilos
from elab_galvez.infrastructure.adapters.pdf_generator.pdf_sections import (
    generar_cabecera,
    generar_seccion_costo_empleador,
    generar_seccion_detalle_haberes,
    generar_seccion_final
)


def generar_pdf(
    recibo: ReciboSueldo,
    assets: AssetsRecibo | None = None,
) -> BytesIO:
    assets = assets or AssetsRecibo()
    
    """Entry point for PDF generation. Orchestrates document flow and concatenates layout sections."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4, rightMargin=20, leftMargin=20, topMargin=15, bottomMargin=15
    )
    
    estilos = construir_estilos()
    (estilo_normal, estilo_negrita, estilo_titulo, estilo_tabla, estilo_tabla_negrita, 
     estilo_tabla_der, estilo_tabla_negrita_der, estilo_tabla_negrita_blanco, 
     estilo_tabla_negrita_der_blanco) = estilos
    
    story = []
    
    # 1. Headers & Employee Info
    story.extend(generar_cabecera(
        recibo, estilo_normal, estilo_negrita, estilo_titulo, estilo_tabla, assets.logo
    ))
    
    # 2. Employer Costs
    story.extend(generar_seccion_costo_empleador(
        recibo, estilo_tabla, estilo_tabla_negrita, estilo_tabla_der, 
        estilo_tabla_negrita_der, estilo_tabla_negrita_blanco, estilo_tabla_negrita_der_blanco
    ))
    
    # 3. Earnings & Deductions
    story.extend(generar_seccion_detalle_haberes(
        recibo, estilo_tabla, estilo_tabla_negrita, estilo_tabla_der, 
        estilo_tabla_negrita_der, estilo_tabla_negrita_blanco, estilo_tabla_negrita_der_blanco
    ))
    
    # 4. Data Visualization & Signatures
    story.extend(generar_seccion_final(
        recibo, estilo_normal, estilo_negrita, estilo_titulo,
        assets.firma_empleador, assets.firma_trabajador
    ))

    doc.build(story)
    buffer.seek(0)
    return buffer