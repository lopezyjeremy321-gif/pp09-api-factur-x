"""Validación con los artefactos OFICIALES: XSD (UN/CEFACT CII D16B, Factur-X 1.09 EN16931, OASIS UBL 2.1), Schematron
EN 16931 (CEN/TC 434, ConnectingEurope 1.3.17) y Schematron XRechnung 3.0.2 (KoSIT 2.6.0), ejecutados con Saxon-HE (saxonche).

Esto NO es una validación homologada: reproduce los mismos artefactos que usan los validadores públicos, y cada
respuesta indica las versiones usadas."""
from __future__ import annotations

import re
import threading
import queue
from concurrent.futures import Future
from functools import lru_cache
from pathlib import Path

from lxml import etree

from . import mensajes
from .cii import RSM
from .modelo import XRECHNUNG
from .ubl import INV

ROOT = Path(__file__).resolve().parent.parent
OF = ROOT / "oficial"
FX = Path(__import__("facturx").__file__).parent / "xsd_and_schematron"
VERSIONES = {"en16931_schematron": "1.3.17", "xrechnung_schematron": "2.6.0 (XRechnung 3.0.2)", "xsd_cii": "UN/CEFACT D16B",
             "xsd_facturx": "Factur-X 1.09 EN16931 (factur-x " + __import__("importlib.metadata").metadata.version("factur-x") + ")", "xsd_ubl": "OASIS UBL 2.1"}
XSLT = {("cii", "en16931"): OF / "en16931" / "EN16931-CII-validation.xslt", ("ubl", "en16931"): OF / "en16931" / "EN16931-UBL-validation.xslt",
        ("cii", "xrechnung"): OF / "xrechnung" / "XRechnung-CII-validation.xsl", ("ubl", "xrechnung"): OF / "xrechnung" / "XRechnung-UBL-validation.xsl"}
SVRL = "http://purl.oclc.org/dsdl/svrl"
CINV = "urn:oasis:names:specification:ubl:schema:xsd:CreditNote-2"
# Identificadores aceptados por los escenarios de la configuración oficial del validador KoSIT (XRechnung 3.0.2, 2026-08-31)
XR_IDS = {XRECHNUNG, XRECHNUNG + "#conformant#urn:xeinkauf.de:kosit:extension:xrechnung_3.0",
          XRECHNUNG + "#compliant#urn:xeinkauf.de:kosit:xrechnung:cvd_0.9"}


@lru_cache(maxsize=None)
def _xsd(nombre: str) -> etree.XMLSchema:
    rutas = {"cii": OF / "xsd" / "cii" / "CrossIndustryInvoice_100pD16B.xsd", "facturx": FX / "facturx-en16931" / "Factur-X_EN16931.xsd",
             "ubl": OF / "xsd" / "ubl" / "maindoc" / "UBL-Invoice-2.1.xsd", "ubl-cn": OF / "xsd" / "ubl" / "maindoc" / "UBL-CreditNote-2.1.xsd"}
    return etree.XMLSchema(etree.parse(str(rutas[nombre])))




# Saxon (GraalVM nativo) debe crearse, usarse y DESTRUIRSE en el mismo hilo: si no, se cae (al usarlo desde el hilo del
# servidor web, o al cerrar Python). Por eso un hilo propio es dueño del procesador y lo libera él mismo al salir.
_cola: queue.Queue = queue.Queue()


def _bucle_saxon():
    from saxonche import PySaxonProcessor
    proc, exes = PySaxonProcessor(license=False), {}
    while True:
        tarea = _cola.get()
        if tarea is None:
            break
        clave, texto, fut = tarea
        try:
            if clave not in exes:
                exes[clave] = proc.new_xslt30_processor().compile_stylesheet(stylesheet_file=str(XSLT[clave]))
            fut.set_result(exes[clave].transform_to_string(xdm_node=proc.parse_xml(xml_text=texto)))
        except Exception as e:  # noqa: BLE001
            fut.set_exception(e)
    exes.clear()
    del proc


_hilo = None
_hilo_lock = threading.Lock()


def _transformar(clave, texto: str) -> str:
    global _hilo
    with _hilo_lock:
        if _hilo is None:
            _hilo = threading.Thread(target=_bucle_saxon, name="saxon")
            _hilo.start()
            threading._register_atexit(lambda: _cola.put(None))  # antes de que Python espere a los hilos
    fut = Future()
    _cola.put((clave, texto, fut))
    return fut.result()


PARSER = etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False)


def seguro(xml: bytes) -> bytes:
    """Las facturas EN 16931 nunca llevan DTD: se rechaza cualquier DOCTYPE/ENTITY (evita XXE y «billion laughs»)."""
    b = xml if isinstance(xml, bytes) else xml.encode("utf-8")
    if b"<!DOCTYPE" in b.upper() or b"<!ENTITY" in b.upper():
        raise ValueError("DOCTYPE/ENTITY declarations are not allowed in e-invoices")
    return b


def detectar(xml: bytes) -> dict:
    root = etree.fromstring(seguro(xml), PARSER)
    if root.tag == f"{{{RSM}}}CrossIndustryInvoice":
        guia = root.xpath("string(//*[local-name()='GuidelineSpecifiedDocumentContextParameter']/*[local-name()='ID'])").strip()
        sintaxis = "cii"
    elif root.tag in (f"{{{INV}}}Invoice", f"{{{CINV}}}CreditNote"):
        guia = root.xpath("string(/*/*[local-name()='CustomizationID'])").strip()
        sintaxis = "ubl"
    else:
        raise ValueError(f"unknown root element {root.tag}; expected CII CrossIndustryInvoice or UBL Invoice/CreditNote")
    # Cualquier identificador que diga «xrechnung» activa las reglas XRechnung (BR-DE-21 avisará si la versión no es la 3.0).
    xr = "xrechnung" in guia.lower()
    if xr:
        formato = f"XRechnung {'CII' if sintaxis == 'cii' else 'UBL'}"
    elif sintaxis == "cii":
        formato = "Factur-X / ZUGFeRD (CII)"
    else:
        formato = "UBL (EN 16931 / Peppol)"
    return {"sintaxis": sintaxis, "guia": guia, "xrechnung": xr, "formato": formato, "credit_note": root.tag == f"{{{CINV}}}CreditNote"}


def _svrl(salida: str, fuente: str) -> list[dict]:
    doc = etree.fromstring(salida.encode("utf-8"))
    out = []
    for fa in doc.iter(f"{{{SVRL}}}failed-assert", f"{{{SVRL}}}successful-report"):
        txt = " ".join("".join(fa.find(f"{{{SVRL}}}text").itertext()).split()) if fa.find(f"{{{SVRL}}}text") is not None else ""
        rid = fa.get("id") or (re.match(r"\[([A-Z0-9-]+[a-z]?)\]", txt).group(1) if re.match(r"\[([A-Z0-9-]+[a-z]?)\]", txt) else "")
        flag = (fa.get("flag") or fa.get("role") or "fatal").lower()
        out.append({"regla": rid, "gravedad": "error" if flag in ("fatal", "error") else "warning" if flag == "warning" else "info",
                    "ubicacion": fa.get("location", ""), "texto_oficial": txt, "fuente": fuente})
    return out


def validar(xml: bytes, idioma: str = "es") -> dict:
    """Devuelve {"valida": bool, "formato", "errores": [...], "avisos": [...], "capas": {...}}. Válida = 0 errores fatales en todas las capas."""
    try:
        info = detectar(xml)
    except etree.XMLSyntaxError as e:
        return {"valida": False, "formato": "?", "errores": [{"regla": "XML", "gravedad": "error", "ubicacion": "", "texto_oficial": str(e), "fuente": "parser",
                                                              "explicacion": mensajes.explicar("XML", idioma)}], "avisos": [], "capas": {}, "versiones": VERSIONES}
    except ValueError as e:
        rid = "DOCTYPE" if "DOCTYPE" in str(e) else "ROOT"
        return {"valida": False, "formato": "?", "errores": [{"regla": rid, "gravedad": "error", "ubicacion": "", "texto_oficial": str(e), "fuente": "parser",
                                                              "explicacion": mensajes.explicar(rid, idioma)}], "avisos": [], "capas": {}, "versiones": VERSIONES}
    hallazgos, capas = [], {}
    # 1) XSD
    if info["sintaxis"] == "cii":
        esquema = "facturx" if info["guia"] == "urn:cen.eu:en16931:2017" else "cii"
    else:
        esquema = "ubl-cn" if info["credit_note"] else "ubl"
    xsd = _xsd(esquema)
    ok = xsd.validate(etree.fromstring(xml, PARSER))
    capas["xsd"] = {"esquema": esquema, "ok": ok}
    for e in xsd.error_log:
        hallazgos.append({"regla": "XSD", "gravedad": "error", "ubicacion": f"line {e.line}", "texto_oficial": e.message, "fuente": f"xsd:{esquema}"})
    # 2) Schematron EN 16931 y 3) XRechnung
    claves = [(info["sintaxis"], "en16931")] + ([(info["sintaxis"], "xrechnung")] if info["xrechnung"] else [])
    texto = xml.decode("utf-8", errors="replace") if isinstance(xml, bytes) else xml
    for clave in claves:
        salida = _transformar(clave, texto.lstrip("﻿"))
        h = _svrl(salida, f"schematron:{clave[1]}")
        capas[f"schematron_{clave[1]}"] = {"errores": sum(1 for x in h if x["gravedad"] == "error"), "avisos": sum(1 for x in h if x["gravedad"] != "error")}
        hallazgos += h
    # 4) Reglas complementarias propias: reglas de la norma EN 16931 que los artefactos oficiales no implementan.
    comp = _complementarias(xml, info["sintaxis"])
    if info["xrechnung"] and info["guia"] not in XR_IDS:
        comp.append({"regla": "XR-SCENARIO", "gravedad": "error", "ubicacion": "BT-24", "fuente": "efx:escenario",
                     "texto_oficial": "The specification identifier (BT-24) mentions XRechnung but matches no scenario of the KoSIT validator configuration "
                                      "for XRechnung 3.0.2 (scenarios.xml requires an exact identifier). Official rule BR-DE-21 only raises a warning."})
    capas["complementarias_efx"] = {"errores": sum(1 for x in comp if x["gravedad"] == "error"), "reglas": ["BR-CO-25", "XR-SCENARIO"]}
    hallazgos += comp
    for x in hallazgos:
        x["explicacion"] = mensajes.explicar(x["regla"], idioma)
    errores = [x for x in hallazgos if x["gravedad"] == "error"]
    return {"valida": not errores, "formato": info["formato"], "guia": info["guia"], "errores": errores,
            "avisos": [x for x in hallazgos if x["gravedad"] != "error"], "capas": capas, "versiones": VERSIONES}


def _complementarias(xml: bytes, sintaxis: str) -> list[dict]:
    root = etree.fromstring(xml)
    if sintaxis == "cii":
        debido = root.xpath("string(//*[local-name()='DuePayableAmount'])")
        hay = root.xpath("//*[local-name()='SpecifiedTradePaymentTerms']/*[local-name()='DueDateDateTime' or local-name()='Description']")
    else:
        debido = root.xpath("string(/*/*[local-name()='LegalMonetaryTotal']/*[local-name()='PayableAmount'])")
        hay = root.xpath("/*/*[local-name()='DueDate' or local-name()='PaymentTerms']/descendant-or-self::*[local-name()='DueDate' or local-name()='Note']")
    try:
        positivo = float(debido) > 0
    except ValueError:
        positivo = False
    # En notas de crédito (UBL CreditNote o tipo 381) solo aviso: el ejemplo oficial de CEN ubl-tc434-creditnote1 no trae ni vencimiento ni condiciones.
    abono = etree.QName(root).localname == "CreditNote" or root.xpath("string(//*[local-name()='ExchangedDocument']/*[local-name()='TypeCode'])").strip() == "381"
    if positivo and not hay:
        return [{"regla": "BR-CO-25", "gravedad": "warning" if abono else "error", "ubicacion": "", "fuente": "efx:complementaria",
                 "texto_oficial": "[BR-CO-25] (EN 16931-1, not implemented in the official Schematron 1.3.17) In case the Amount due for payment (BT-115) is positive, either the Payment due date (BT-9) or the Payment terms (BT-20) shall be present."}]
    return []


def reglas(resultado: dict) -> set[str]:
    return {x["regla"] for x in resultado["errores"]}
