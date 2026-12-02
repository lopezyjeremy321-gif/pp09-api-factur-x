"""API HTTP (FastAPI). Arranque local:  uvicorn efx.api:app --port 4611

Todas las rutas reciben el documento en el cuerpo tal cual (curl --data-binary @factura.xml), sin multipart.
No guarda nada: cada petición se procesa en memoria y se descarta."""
from __future__ import annotations

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse, Response

from . import NoSoportado, a_xml, convertir, desde_dict
from . import pdf as pdfmod
from .validar import VERSIONES, validar

MAX = 5 * 1024 * 1024
app = FastAPI(title="efx · Factur-X / XRechnung API", version="0.1.0",
              description="Generate, validate and convert EN 16931 e-invoices (Factur-X / ZUGFeRD, XRechnung CII and UBL) with the official "
                          "CEN and KoSIT validation artefacts. Demo project: not an officially approved product and not tax advice.")


async def _cuerpo(req: Request) -> bytes:
    b = await req.body()
    if not b:
        raise HTTPException(400, "empty body: send the document with --data-binary @file")
    if len(b) > MAX:
        raise HTTPException(413, "document larger than 5 MB")
    return b


def _xml_de(b: bytes) -> bytes:
    return pdfmod.extraer_xml(b) if b[:5] == b"%PDF-" else b


@app.get("/v1/health")
def salud():
    return {"ok": True, "artefactos": VERSIONES}


@app.post("/v1/validate")
async def validar_ruta(req: Request, lang: str = Query("en", pattern="^(en|es)$")):
    """XML (CII/UBL) o PDF Factur-X/ZUGFeRD. Responde 200 con valida=true/false y la lista de reglas que fallan."""
    b = await _cuerpo(req)
    try:
        xml = _xml_de(b)
    except Exception as e:  # PDF sin XML incrustado o dañado
        raise HTTPException(422, f"PDF without embedded e-invoice XML: {e}") from None
    r = validar(xml, lang)
    r["contenedor"] = "pdf" if b[:5] == b"%PDF-" else "xml"
    return r


@app.post("/v1/convert")
async def convertir_ruta(req: Request, to: str = Query(..., pattern="^(cii|ubl)$")):
    """CII <-> UBL por el modelo común. 422 si la factura usa algo que el modelo no cubre (nunca se pierden datos en silencio)."""
    b = _xml_de(await _cuerpo(req))
    try:
        out = convertir(b, to)
    except NoSoportado as e:
        return JSONResponse({"error": "unsupported", "detalle": str(e)}, status_code=422)
    except ValueError as e:
        raise HTTPException(400, str(e)) from None
    r = validar(out)
    return Response(out, media_type="application/xml", headers={"X-Efx-Valid": str(r["valida"]).lower()})


@app.post("/v1/invoices/xml")
async def generar_xml(req: Request, syntax: str = Query("cii", pattern="^(cii|ubl)$")):
    """JSON del modelo común -> XML (perfil «en16931» o «xrechnung»). Se valida antes de devolverlo."""
    try:
        f = desde_dict(await req.json())
    except NoSoportado as e:
        return JSONResponse({"error": "unsupported", "detalle": str(e)}, status_code=422)
    except (ValueError, TypeError) as e:
        raise HTTPException(400, str(e)) from None
    out = a_xml(f, syntax)
    r = validar(out)
    if not r["valida"]:
        return JSONResponse({"error": "invalid", "errores": r["errores"]}, status_code=422)
    return Response(out, media_type="application/xml")


@app.post("/v1/invoices/facturx")
async def generar_facturx(req: Request, lang: str = Query("en", pattern="^(en|es|de|fr)$")):
    """JSON del modelo común -> PDF/A-3 Factur-X (XML CII incrustado). Se valida el XML antes de incrustarlo."""
    try:
        f = desde_dict(await req.json())
    except (ValueError, TypeError) as e:
        raise HTTPException(400, str(e)) from None
    r = validar(a_xml(f, "cii"))
    if not r["valida"]:
        return JSONResponse({"error": "invalid", "errores": r["errores"]}, status_code=422)
    return Response(pdfmod.factur_x(f, lang), media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="{f.numero}.pdf"'})


@app.post("/v1/extract")
async def extraer(req: Request):
    """PDF Factur-X/ZUGFeRD -> XML incrustado."""
    b = await _cuerpo(req)
    try:
        return Response(pdfmod.extraer_xml(b), media_type="application/xml")
    except Exception as e:
        raise HTTPException(422, str(e)) from None
