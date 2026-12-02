"""PDF legible + Factur-X (PDF/A-3 con el XML CII incrustado como factur-x.xml).

El PDF base lo dibuja ReportLab con fuentes OFL incrustadas (Commissioner, Spline Sans Mono); pikepdf añade el
OutputIntent sRGB que PDF/A exige; la librería factur-x (Akretion, BSD) incrusta el XML y escribe los metadatos XMP."""
from __future__ import annotations

import io
from decimal import Decimal
from pathlib import Path

import pikepdf
from facturx import generate_from_binary, get_facturx_xml_from_pdf
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

from . import cii
from .modelo import Factura

F = Path(__file__).resolve().parent / "fuentes"
_reg = False
ETQ = {
    "de": {"t": "Rechnung", "n": "Rechnungsnummer", "f": "Rechnungsdatum", "v": "Fällig am", "l": "Leistungsdatum", "r": "Käuferreferenz",
           "pos": "Pos.", "art": "Bezeichnung", "cant": "Menge", "pre": "Einzelpreis", "imp": "Betrag", "iva": "USt.", "neto": "Summe netto",
           "tiva": "Umsatzsteuer", "tot": "Gesamtbetrag", "pag": "Zahlbetrag", "banco": "Bankverbindung", "pagado": "Bereits gezahlt"},
    "fr": {"t": "Facture", "n": "N° de facture", "f": "Date", "v": "Échéance", "l": "Date de livraison", "r": "Référence acheteur",
           "pos": "N°", "art": "Désignation", "cant": "Qté", "pre": "Prix unitaire HT", "imp": "Montant HT", "iva": "TVA", "neto": "Total HT",
           "tiva": "TVA", "tot": "Total TTC", "pag": "Net à payer", "banco": "Coordonnées bancaires", "pagado": "Acompte versé"},
    "es": {"t": "Factura", "n": "N.º de factura", "f": "Fecha", "v": "Vencimiento", "l": "Fecha de entrega", "r": "Referencia del comprador",
           "pos": "N.º", "art": "Concepto", "cant": "Cant.", "pre": "Precio", "imp": "Importe", "iva": "IVA", "neto": "Base imponible",
           "tiva": "IVA", "tot": "Total", "pag": "A pagar", "banco": "Datos bancarios", "pagado": "Pagado"},
    "en": {"t": "Invoice", "n": "Invoice no.", "f": "Date", "v": "Due date", "l": "Delivery date", "r": "Buyer reference",
           "pos": "#", "art": "Description", "cant": "Qty", "pre": "Unit price", "imp": "Amount", "iva": "VAT", "neto": "Net total",
           "tiva": "VAT", "tot": "Total", "pag": "Amount due", "banco": "Bank details", "pagado": "Paid"},
}


def _fuentes():
    global _reg
    if not _reg:
        pdfmetrics.registerFont(TTFont("Com", str(F / "Commissioner-400.ttf")))
        pdfmetrics.registerFont(TTFont("ComB", str(F / "Commissioner-700.ttf")))
        pdfmetrics.registerFont(TTFont("Mono", str(F / "SplineSansMono-400.ttf")))
        _reg = True


def _m(x: Decimal, moneda: str) -> str:
    return f"{x:,.2f} {moneda}".replace(",", " ")


def pdf_legible(f: Factura, idioma: str = "en") -> bytes:
    _fuentes()
    e = ETQ.get(idioma, ETQ["en"])
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4, initialFontName="Com", initialFontSize=9, invariant=1, pageCompression=1)
    c.setTitle(f"{e['t']} {f.numero}")
    c.setAuthor(f.vendedor.nombre)
    c.setSubject(f"{e['t']} {f.numero} — {f.comprador.nombre}")
    c.setCreator("efx (pp09-api-factur-x)")
    w, h = A4
    tinta, acento = (0.09, 0.12, 0.16), (0.07, 0.36, 0.33)
    c.setFillColorRGB(*acento)
    c.rect(0, h - 14 * mm, w, 14 * mm, stroke=0, fill=1)
    c.setFillColorRGB(1, 1, 1)
    c.setFont("ComB", 11)
    c.drawString(18 * mm, h - 9 * mm, f.vendedor.nombre)
    c.setFont("Mono", 8)
    c.drawRightString(w - 18 * mm, h - 9 * mm, f"{f.guia.split('#')[-1]}")
    c.setFillColorRGB(*tinta)
    y = h - 28 * mm
    c.setFont("ComB", 20)
    c.drawString(18 * mm, y, e["t"])
    c.setFont("Com", 8.5)
    v = f.vendedor
    for i, s in enumerate([v.calle, f"{v.cp} {v.ciudad}".strip(), v.pais, f"VAT {v.id_iva}" if v.id_iva else "", v.contacto_email or v.email]):
        if s:
            c.drawRightString(w - 18 * mm, h - 22 * mm - i * 4 * mm, s)
    y -= 18 * mm
    b = f.comprador
    c.setFont("ComB", 10)
    c.drawString(18 * mm, y, b.nombre)
    c.setFont("Com", 9)
    for i, s in enumerate([b.calle, f"{b.cp} {b.ciudad}".strip(), b.pais, f"VAT {b.id_iva}" if b.id_iva else ""]):
        if s:
            c.drawString(18 * mm, y - (i + 1) * 4.4 * mm, s)
    datos = [(e["n"], f.numero), (e["f"], f.fecha)] + ([(e["v"], f.vencimiento)] if f.vencimiento else []) + \
            ([(e["l"], f.entrega)] if f.entrega else []) + ([(e["r"], f.referencia_comprador)] if f.referencia_comprador else [])
    for i, (k, val) in enumerate(datos):
        c.setFont("Com", 8.5)
        c.drawString(120 * mm, y - i * 4.6 * mm, k)
        c.setFont("Mono", 8.5)
        c.drawRightString(w - 18 * mm, y - i * 4.6 * mm, val)
    y -= 30 * mm
    cols = [18, 28, 130, 150, 174, 192]  # x en mm: texto alineado a la izquierda (2 primeras) o a la derecha (resto)
    c.setFillColorRGB(0.93, 0.95, 0.94)
    c.rect(16 * mm, y - 2 * mm, w - 32 * mm, 7 * mm, stroke=0, fill=1)
    c.setFillColorRGB(*tinta)
    c.setFont("ComB", 8.5)
    for x, k, der in zip(cols, ("pos", "art", "cant", "iva", "pre", "imp"), (0, 0, 1, 1, 1, 1)):
        (c.drawRightString if der else c.drawString)(x * mm, y, e[k])
    c.setFont("Com", 9)
    for ln in f.lineas:
        y -= 7 * mm
        c.drawString(18 * mm, y, ln.id)
        c.drawString(28 * mm, y, ln.nombre[:52])
        c.setFont("Mono", 8.5)
        c.drawRightString(130 * mm, y, f"{ln.cantidad.normalize():f} {ln.unidad}")
        c.drawRightString(150 * mm, y, f"{ln.iva_categoria} {ln.iva_tasa.normalize():f}%")
        c.drawRightString(174 * mm, y, f"{ln.precio:,.2f}")
        c.drawRightString(192 * mm, y, f"{ln.importe:,.2f}")
        c.setFont("Com", 9)
    t = f.totales()
    y -= 12 * mm
    filas = [(e["neto"], t["base"])] + [(f"{e['tiva']} {d['categoria']} {d['tasa'].normalize():f}% · {d['base']:,.2f}", d["cuota"]) for d in f.desglose()] + \
            [(e["tot"], t["total"])] + ([(e["pagado"], t["pagado"])] if t["pagado"] else []) + [(e["pag"], t["a_pagar"])]
    for i, (k, val) in enumerate(filas):
        fuerte = i == len(filas) - 1
        c.setFont("ComB" if fuerte else "Com", 10 if fuerte else 9)
        c.drawString(110 * mm, y, k)
        c.drawRightString(w - 18 * mm, y, _m(val, f.moneda))
        y -= 5.5 * mm
    y -= 4 * mm
    c.setFont("Com", 8.5)
    for k, val in [("", f.condiciones_pago)] + [("", d["motivo"]) for d in f.desglose() if d["motivo"]] + ([("", f.nota)] if f.nota else []):
        if val:
            c.drawString(18 * mm, y, val[:110])
            y -= 4.6 * mm
    if f.iban:
        c.setFont("ComB", 8.5)
        c.drawString(18 * mm, 30 * mm, e["banco"])
        c.setFont("Mono", 8.5)
        c.drawString(18 * mm, 25 * mm, f"IBAN {f.iban}" + (f"  BIC {f.bic}" if f.bic else ""))
    c.setFont("Com", 7)
    c.setFillColorRGB(0.3, 0.33, 0.36)
    c.drawString(18 * mm, 14 * mm, "Fictitious demo document / Documento ficticio de demostración — github.com/lopezyjeremy321-gif/pp09-api-factur-x")
    c.showPage()
    c.save()
    return buf.getvalue()


def _output_intent(pdf: bytes) -> bytes:
    with pikepdf.open(io.BytesIO(pdf)) as p:
        icc = pikepdf.Stream(p, (F / "sRGB.icc").read_bytes())
        icc.N = 3
        p.Root.OutputIntents = pikepdf.Array([pikepdf.Dictionary(Type=pikepdf.Name.OutputIntent, S=pikepdf.Name.GTS_PDFA1,
                                                                 OutputConditionIdentifier="sRGB IEC61966-2.1", Info="sRGB IEC61966-2.1",
                                                                 DestOutputProfile=p.make_indirect(icc))])
        out = io.BytesIO()
        p.save(out, static_id=True)
        return out.getvalue()


def factur_x(f: Factura, idioma: str = "en", pdf_base: bytes | None = None) -> bytes:
    """Genera el PDF/A-3 Factur-X. Si se da pdf_base (el PDF de su sistema), se usa ese en lugar del dibujado aquí;
    para que el resultado sea PDF/A-3 válido, ese PDF debe tener las fuentes incrustadas."""
    xml = cii.a_xml(f)
    base = _output_intent(pdf_base or pdf_legible(f, idioma))
    return generate_from_binary(base, xml, flavor="factur-x", level="autodetect", check_xsd=f.perfil == "en16931", lang=idioma,
                                pdf_metadata={"author": f.vendedor.nombre, "keywords": "Factur-X, invoice", "title": f"{f.vendedor.nombre}: {f.numero}",
                                              "subject": f"Invoice {f.numero} for {f.comprador.nombre}"})


def extraer_xml(pdf: bytes) -> bytes:
    nombre, xml = get_facturx_xml_from_pdf(pdf, check_xsd=False)
    if not xml:
        raise ValueError("no embedded Factur-X/ZUGFeRD/XRechnung XML found in this PDF")
    return xml
